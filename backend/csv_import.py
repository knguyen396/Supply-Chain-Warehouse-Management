import csv
import io
import json
import re
import unicodedata
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError
from pymysql.err import IntegrityError

from .auth import admin_only
from .database import catalog_name_key, catalog_name_keys, lock_workspace, session, warehouse_capacity
from .schemas import Identifier, Product, Stock, WarehouseCreate

router = APIRouter(prefix="/api/import", tags=["CSV"], dependencies=[Depends(admin_only)])
Kind = Literal["warehouses", "products", "inventory"]
MAX_BYTES = 1024 * 1024
MAX_ROWS = 2000


class InventoryRow(Stock):
    warehouse_id: Identifier
    product_id: Identifier


CONFIG = {
    "warehouses": ("warehouse", WarehouseCreate, ("warehouse_id",)),
    "products": ("product", Product, ("product_id",)),
    "inventory": ("inventory", InventoryRow, ("warehouse_id", "product_id")),
}
ALIASES = {
    "warehouse_id": ("ma kho",),
    "warehouse_name": ("ten kho",),
    "location_address": ("dia chi",),
    "capacity": ("suc chua",),
    "product_id": ("ma san pham", "ma hang", "sku"),
    "product_name": ("ten san pham", "ten mat hang", "ten hang"),
    "unit": ("don vi", "don vi tinh", "dvt"),
    "unit_price": ("don gia", "gia"),
    "min_reorder_level": ("nguong nhap hang", "nguong ton", "ton toi thieu"),
    "quantity_on_hand": ("so luong", "ton kho", "so luong ton"),
}


def normalized(value):
    value = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return re.sub(r"[\s_-]+", " ", "".join(c for c in value if not unicodedata.combining(c))).strip()


async def upload(request):
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "text/csv":
        raise HTTPException(415, "Chỉ hỗ trợ file CSV.")
    data = bytearray()
    async for part in request.stream():
        if len(data) + len(part) > MAX_BYTES:
            raise HTTPException(413, "File CSV không được vượt quá 1 MB.")
        data.extend(part)
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(422, "Hãy lưu file theo định dạng CSV UTF-8.") from None


def csv_rows(text):
    first = text.partition("\n")[0]
    try:
        delim = csv.Sniffer().sniff(first, delimiters=",;\t").delimiter
    except csv.Error:
        delim = ","
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delim, strict=True)
    try:
        headers = [h.strip() for h in next(reader, [])]
        if not headers or len(headers) > 60 or any(not h or len(h) > 100 for h in headers):
            raise HTTPException(422, "Tiêu đề CSV trống hoặc không hợp lệ.")
        keys = [normalized(h) for h in headers]
        if len(keys) != len(set(keys)):
            raise HTTPException(422, "Tên các cột CSV không được trùng nhau.")
        if "workspace id" in keys:
            raise HTTPException(422, "Không đưa workspace_id vào file CSV.")
        records = []
        while True:
            line = reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            if any(cell.strip() for cell in row):
                records.append((line, row))
                if len(records) > MAX_ROWS:
                    raise HTTPException(413, "Mỗi file chỉ được nhập tối đa 2.000 dòng.")
        if not records:
            raise HTTPException(422, "CSV chưa có dữ liệu.")
        return headers, records
    except csv.Error:
        raise HTTPException(422, f"CSV không đúng định dạng gần dòng {reader.line_num}.") from None


def inspect_csv(kind, text):
    headers, records = csv_rows(text)
    fields = list(CONFIG[kind][1].model_fields)
    by_name = {normalized(header): header for header in headers}
    mapping = {}
    for field in fields:
        matches = [by_name[name] for name in (normalized(field), *ALIASES.get(field, ())) if name in by_name]
        if len(matches) == 1:
            mapping[field] = matches[0]
    return {"headers": headers, "fields": fields, "mapping": mapping, "total": len(records),
            "optional": ["min_reorder_level"] if kind == "products" else []}


def process_csv(kind, text, mapping, wid, commit):
    table, model, keys = CONFIG[kind]
    fields = list(model.model_fields)
    headers, records = csv_rows(text)
    if mapping is None:
        mapping = inspect_csv(kind, text)["mapping"]
    if (not isinstance(mapping, dict) or any(f not in fields for f in mapping)
            or any(not isinstance(h, str) or h not in headers for h in mapping.values())
            or len(set(mapping.values())) != len(mapping)):
        raise HTTPException(422, "Mỗi cột dữ liệu phải được ghép với một cột CSV khác nhau.")
    missing = [f for f in fields if f not in mapping and not (kind == "products" and f == "min_reorder_level")]
    if missing:
        raise HTTPException(422, "Chưa ghép cột bắt buộc: " + ", ".join(missing))
    indices = {f: headers.index(h) for f, h in mapping.items()}
    errors, parsed, seen = [], [], set()
    with session() as cursor:
        if commit:
            lock_workspace(cursor, wid)
        def existing(table_name, columns):
            cursor.execute(f"SELECT {', '.join(columns)} FROM {table_name} WHERE workspace_id = %s", (wid,))
            return {tuple(str(r[key]).casefold() for key in columns) for r in cursor.fetchall()}

        old = existing(table, keys)
        warehouse_names = catalog_name_keys(cursor, wid, "warehouse") if kind == "warehouses" else set()
        warehouses = existing("warehouse", ("warehouse_id",)) if kind == "inventory" else set()
        products = existing("product", ("product_id",)) if kind == "inventory" else set()
        limits = {r["warehouse_id"].casefold(): (r["capacity"], r["stock"])
                  for r in warehouse_capacity(cursor, wid)} if kind == "inventory" else {}
        for line, raw in records:
            if len(raw) != len(headers):
                errors.append({"line": line, "message": "Số cột không khớp với tiêu đề."})
                continue
            values = {f: raw[i].strip() for f, i in indices.items()}
            if kind == "products" and not values.get("min_reorder_level"):
                values["min_reorder_level"] = "0"
            try:
                item = model.model_validate(values)
            except ValidationError as exc:
                field = exc.errors()[0]["loc"][0]
                errors.append({"line": line, "message": f"Giá trị không hợp lệ ở cột {field}."})
                continue
            key = tuple(getattr(item, field).casefold() for field in keys)
            if key in seen or key in old:
                errors.append({"line": line, "message": "Mã đã tồn tại hoặc bị lặp trong file."})
                continue
            if kind == "inventory" and ((key[0],) not in warehouses or (key[1],) not in products):
                errors.append({"line": line, "message": "Kho hoặc sản phẩm không tồn tại trong workspace này."})
                continue
            seen.add(key)
            if kind == "warehouses":
                name_key = catalog_name_key(item.warehouse_name)
                if name_key in warehouse_names:
                    errors.append({"line": line, "message": "Tên kho đã tồn tại trong workspace hoặc bị lặp trong file."})
                    continue
                warehouse_names.add(name_key)
            if kind == "inventory":
                limit, stock = limits[key[0]]
                new_stock = stock + item.quantity_on_hand
                if item.quantity_on_hand and new_stock > limit:
                    errors.append({"line": line, "message": f"Kho {item.warehouse_id} sẽ có {int(new_stock)} đơn vị, vượt sức chứa {limit}."})
                    continue
                limits[key[0]] = (limit, new_stock)
            parsed.append(item)
        if commit and not errors:
            placeholders = ", ".join(["%s"] * (len(fields) + 1))
            try:
                cursor.executemany(f"INSERT INTO {table} (workspace_id, {', '.join(fields)}) VALUES ({placeholders})",
                                   [(wid, *(getattr(item, f) for f in fields)) for item in parsed])
            except IntegrityError:
                raise HTTPException(409, "Dữ liệu đã thay đổi. Hãy xem trước lại; chưa có bản ghi nào được ghi.") from None
    return {"total": len(records), "valid": len(parsed), "error_count": len(errors), "errors": errors[:30],
            "columns": fields, "preview": [item.model_dump(mode="json") for item in parsed[:10]],
            "inserted": len(parsed) if commit and not errors else 0}


@router.post("/{kind}/inspect")
async def inspect_file(kind: Kind, request: Request):
    return await run_in_threadpool(inspect_csv, kind, await upload(request))


@router.post("/{kind}")
async def import_file(kind: Kind, request: Request, commit: bool = False, columns: str | None = None,
                      actor=Depends(admin_only)):
    try:
        mapping = json.loads(columns) if columns is not None else None
    except (json.JSONDecodeError, RecursionError):
        raise HTTPException(422, "Cấu hình ghép cột không hợp lệ.") from None
    return await run_in_threadpool(process_csv, kind, await upload(request), mapping, actor["workspace_id"], commit)
