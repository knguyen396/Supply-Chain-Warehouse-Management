import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pymysql import MySQLError

from .auth import auth
from .csv_import import router as csv_import
from .database import ROOT
from .routes import api

app = FastAPI(title="Warehouse Logistics API", version="1.0.0")
app.include_router(auth)
app.include_router(api)
app.include_router(csv_import)
app.mount("/assets", StaticFiles(directory=ROOT / "frontend" / "assets"), name="assets")

BUSINESS_MESSAGES = {
    "BOM cycle: product cannot contain itself": "Không thể chọn chính sản phẩm này làm linh kiện.",
    "BOM cycle: indirect cycle detected": "Không thể thêm linh kiện vì sẽ tạo vòng lặp trong BOM.",
    "Insufficient source inventory": "Kho nguồn không đủ hàng để hoàn tất chuyến.",
    "Cannot dispatch or complete shipment without details": "Chuyến hàng cần ít nhất một dòng sản phẩm.",
    "Cannot complete supplier order without details": "Đơn nhập cần ít nhất một dòng sản phẩm.",
    "Invalid shipment status transition": "Không thể chuyển chuyến sang trạng thái này.",
    "Invalid supplier order status transition": "Không thể chuyển đơn nhập sang trạng thái này.",
}


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]
    field = ".".join(str(part) for part in error["loc"][1:])
    if error["loc"] == ("body", "order_quantity"):
        return JSONResponse({"detail": "Số lượng đơn nhập phải là số nguyên từ 1 đến 10.000."}, status_code=422)
    if error["loc"] == ("body", "quantity_required"):
        return JSONResponse({"detail": "Số lượng linh kiện phải là số nguyên từ 1 đến 100.000."}, status_code=422)
    quantity_labels = {
        "capacity": "Sức chứa kho",
        "quantity_on_hand": "Số lượng tồn kho",
        "min_reorder_level": "Ngưỡng nhập lại",
        "shipped_quantity": "Số lượng chuyển kho",
    }
    if error["loc"][0] == "body" and field in quantity_labels and error["type"] == "less_than_equal":
        return JSONResponse({"detail": f"{quantity_labels[field]} không được vượt quá 100.000."}, status_code=422)
    supplier_fields = {
        "contact_email": "Email",
        "phone_number": "Số điện thoại",
        "address": "Địa chỉ",
    }
    if request.url.path.split("/")[:3] == ["", "api", "suppliers"] and field in supplier_fields:
        label = supplier_fields[field]
        message = {
            "missing": f"{label} nhà cung cấp là bắt buộc.",
            "string_type": f"{label} nhà cung cấp phải là văn bản và không được để trống.",
            "string_too_short": f"{label} nhà cung cấp không được để trống.",
            "string_too_long": f"{label} nhà cung cấp quá dài.",
        }.get(error["type"])
        if message is None and error["type"] == "value_error":
            message = str(error["ctx"]["error"])
        if message:
            return JSONResponse({"detail": message}, status_code=422)
    return JSONResponse({"detail": f"{field}: {error['msg']}"}, status_code=422)


@app.exception_handler(MySQLError)
async def database_error(request: Request, exc: MySQLError):
    code = exc.args[0] if exc.args else None
    if code == 1644:
        detail = BUSINESS_MESSAGES.get(exc.args[1] if len(exc.args) > 1 else None,
                                       "Thao tác vi phạm quy tắc nghiệp vụ.")
        return JSONResponse({"detail": detail}, status_code=409)
    messages = {
        1062: (409, "Mã hoặc giá trị duy nhất đã tồn tại."),
        1451: (409, "Dữ liệu đang được tham chiếu và chưa thể xóa."),
        1217: (409, "Dữ liệu đang được tham chiếu và chưa thể xóa."),
        1452: (409, "Kho, sản phẩm hoặc bản ghi liên quan không tồn tại."),
        1264: (422, "Giá trị vượt giới hạn lưu trữ."),
        3819: (422, "Giá trị không thỏa ràng buộc của cơ sở dữ liệu."),
        1205: (409, "Dữ liệu đang được cập nhật. Hãy thử lại."),
        1213: (409, "Có thao tác đồng thời trên cùng dữ liệu. Hãy thử lại."),
        1045: (503, "Không thể đăng nhập MySQL. Hãy kiểm tra cấu hình .env."),
        1049: (503, "Chưa tìm thấy schema. Hãy cài bộ SQL workspace."),
        1146: (503, "Thiếu bảng hoặc view. Hãy kiểm tra bộ SQL workspace."),
        2003: (503, "Không kết nối được MySQL. Hãy kiểm tra máy chủ và .env."),
    }
    if code not in messages:
        logging.getLogger(__name__).error("MySQL operation failed with code %s", code)
    status, message = messages.get(code, (500, "Cơ sở dữ liệu không thể hoàn thành thao tác."))
    return JSONResponse({"detail": message}, status_code=status)
