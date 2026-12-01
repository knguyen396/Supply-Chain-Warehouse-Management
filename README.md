# Supply Chain & Warehouse Logistics Network Management System

Đồ án **Cơ sở dữ liệu (INT1313)** · **Nhóm G3** · **Học kỳ 1, năm học 2026–2027**

- **Mã lớp học phần:** Cần điền theo danh sách lớp chính thức trước khi nộp.
- **Repository:** [Supply-Chain-Warehouse-Management](https://github.com/knguyen396/Supply-Chain-Warehouse-Management)

Hệ thống quản lý tồn kho nhiều kho, đơn nhập từ nhà cung cấp, chuyển hàng giữa các kho, cấu trúc sản phẩm nhiều cấp (BOM) và cảnh báo nhập hàng. FastAPI phục vụ giao diện HTML/CSS/JavaScript và REST API trên cùng địa chỉ. MySQL lưu dữ liệu, kiểm tra ràng buộc và chạy trigger cho các nghiệp vụ như đồng bộ tổng tiền đơn nhập và cập nhật tồn kho khi hoàn tất chuyển hàng.

Mỗi workspace có dữ liệu và thành viên riêng. Người dùng đăng ký workspace mới sẽ trở thành Admin của workspace đó.

## Kiểm thử nhanh dành cho giảng viên

| Nếu muốn… | Bắt đầu ở đâu | Dữ liệu và tài khoản |
| --- | --- | --- |
| Xem và thử chức năng ngay trên trình duyệt | [Website trên Railway](https://supply-chain-warehouse-management-production.up.railway.app/) · [Hướng dẫn test web](#kiểm-thử-trên-web-railway) | Dùng tài khoản demo bên dưới để vào workspace đã nạp dữ liệu. Không cần cài MySQL hay chạy file SQL. |
| Xem cả giao diện, dữ liệu và kết quả SQL | [Hướng dẫn test local](#kiểm-thử-local-trên-windows) | Nạp `02_mock_data.sql` trên MySQL của máy, sau đó tạo một tài khoản web gắn với **Demo G3**. |

### Kiểm thử trên web Railway

| Thông tin đăng nhập | Giá trị |
| --- | --- |
| Website | [Kho vận G3 trên Railway](https://supply-chain-warehouse-management-production.up.railway.app/) |
| Tên đăng nhập | `g3_giangvien_14490f` |
| Mật khẩu | `A8!nhA8BwAGpHwd` |
| Workspace | **G3 Demo - Giang vien** |

1. Mở website, điền tên đăng nhập và mật khẩu trong bảng, rồi chọn **Đăng nhập**. Đây là tài khoản **website**, không phải tài khoản Railway hay MySQL.
2. Trên thanh đầu trang, kiểm tra đang ở **G3 Demo - Giang vien**. Workspace này tách riêng khỏi dữ liệu của nhóm; có thể thử cả thao tác tạo, sửa và hoàn tất chuyển kho bằng tài khoản demo. Không cần nhập CSV, chạy SQL hoặc đăng ký thêm tài khoản.
3. Có thể kiểm tra theo các ví dụ sau:

   | Mục | Ví dụ để thử |
   | --- | --- |
   | Tổng quan và Tồn kho | Mở Tổng quan để xem số liệu; vào Tồn kho và tìm `W001` / `P002`. |
   | Kho hàng và Sản phẩm & BOM | Mở kho `W001`; chọn **Xem BOM** ở sản phẩm `P001` (Laptop Kit). |
   | Nhà cung cấp và Đơn nhập hàng | Xem nhà cung cấp `S001` và đơn `O001`, có hai dòng chi tiết với tổng **125.000.000**. |
   | Chuyển kho | Mở chuyến nháp `SH004`, chọn **Bắt đầu vận chuyển** rồi **Hoàn tất chuyển kho**. Tồn `P002` giảm 4 ở `W003` và tăng 4 ở `W001`. Chuyến chỉ hoàn tất một lần. |
   | Cảnh báo nhập hàng | Xem cảnh báo `W001` / `P001`: tồn ban đầu 6, dưới ngưỡng 10. Tăng tồn lên 10 và kiểm tra cảnh báo tự chuyển sang đã xử lý. |
   | Tài khoản | Vào menu **Tài khoản** để tạo một nhân viên thử và chọn vai trò, sau đó đăng nhập bằng tài khoản đó trong cửa sổ riêng để đối chiếu quyền. |

Dữ liệu web dùng bộ mẫu mở rộng: 4 kho, 32 sản phẩm, 112 bản ghi tồn kho, 5 nhà cung cấp, 8 đơn nhập và 6 chuyến chuyển kho, kèm chi tiết, BOM và cảnh báo. Mã và ngày tạo cảnh báo trên web do MySQL sinh ra. Thay đổi trong lúc test được lưu trong **G3 Demo - Giang vien**, không tự hoàn nguyên sau khi đăng xuất. Nếu muốn tự bắt đầu từ dữ liệu trống, dùng **Đăng ký workspace riêng** ở màn hình đăng nhập.

Đây là tài khoản demo công khai chỉ dùng với dữ liệu giả lập. Không nhập thông tin thật vào workspace này. Nhóm nên kiểm tra lại bộ dữ liệu trước buổi chấm và đổi mật khẩu sau khi chấm xong.

## Chức năng

| Mục | Thao tác chính |
| --- | --- |
| Tổng quan | Xem số kho, sản phẩm, tổng tồn và các cảnh báo trong phạm vi quyền. |
| Kho hàng | Tạo, sửa, tra cứu kho; xem tồn theo kho. |
| Sản phẩm & BOM | Quản lý sản phẩm, xem BOM nhiều cấp và thêm quan hệ linh kiện thủ công. |
| Tồn kho | Tra cứu và điều chỉnh số lượng của từng sản phẩm tại từng kho. |
| Nhà cung cấp và đơn nhập | Quản lý liên hệ, đơn và các dòng chi tiết; tổng tiền tự đồng bộ. |
| Chuyển kho | Lập chuyến, bắt đầu vận chuyển và hoàn tất để cập nhật tồn kho nguồn và đích. |
| Cảnh báo nhập hàng | Theo dõi sản phẩm dưới ngưỡng tồn; cảnh báo tự đóng khi không còn dưới ngưỡng. |
| Tài khoản và CSV | Quản lý vai trò trong workspace; nhập CSV kho, sản phẩm và tồn kho. |

## Công nghệ

| Thành phần | Công nghệ |
| --- | --- |
| Giao diện | HTML, CSS, JavaScript |
| API và máy chủ web | Python, FastAPI, Uvicorn |
| Cơ sở dữ liệu | MySQL, InnoDB |
| Kết nối và kiểm tra dữ liệu | PyMySQL, Pydantic |
| Cấu hình | python-dotenv, biến môi trường |
| Kiểm thử | unittest, SQL assertions, Chrome cho test giao diện |

## Kiến trúc hệ thống

```text
Trình duyệt
    │ HTTP / JSON + cookie phiên
    ▼
FastAPI ── phục vụ HTML, CSS và JavaScript
    │ PyMySQL / SQL transactions
    ▼
MySQL ── bảng, khóa, ràng buộc, view và trigger
```

Trình duyệt không kết nối trực tiếp với MySQL. FastAPI xác định tài khoản và workspace đang chọn, kiểm tra quyền, rồi chạy SQL. Các khóa ghép có `workspace_id` ngăn bản ghi nghiệp vụ tham chiếu sang workspace khác.

## Cấu trúc thư mục

```text
Supply-Chain-Warehouse-Management/
├── backend/
│   ├── main.py           # Điểm vào FastAPI và xử lý lỗi
│   ├── auth.py           # Phiên, workspace và phân quyền
│   ├── routes.py         # API nghiệp vụ
│   ├── schemas.py        # Kiểm tra dữ liệu đầu vào
│   ├── csv_import.py     # Ghép cột, xem trước và nhập CSV
│   ├── database.py       # Kết nối và giao dịch MySQL
│   └── create_admin.py   # Tạo Admin cho workspace có sẵn
├── frontend/
│   ├── index.html
│   └── assets/
├── database/            # 9 script SQL chính thức của bản Workspace
├── docs/                # Thiết kế và tài liệu Phase 1–2
├── tests/               # Kiểm thử API, workspace và giao diện
├── .env.example
├── requirements.txt
└── README.md
```

## Mã nguồn, tài liệu và dữ liệu

| Vị trí | Nội dung |
| --- | --- |
| [`backend/`](backend/) | FastAPI, kết nối MySQL, API nghiệp vụ, đăng nhập, phân quyền và công cụ tạo Admin. |
| [`frontend/`](frontend/) | Giao diện quản lý kho bằng HTML, CSS và JavaScript. |
| [`database/`](database/) | Schema, dữ liệu mẫu, 10 truy vấn phân tích, views, triggers và kiểm thử SQL. |
| [`tests/`](tests/) | Kiểm thử tích hợp API với MySQL, gồm xác thực, phân quyền, đơn nhập và chuyển kho. |
| [`docs/`](docs/) | Yêu cầu nghiệp vụ, sơ đồ EER, ánh xạ lược đồ, Data Dictionary và chứng minh chuẩn hóa. |
| [Báo cáo Phase 1](REPORT%20PHASE%201_G3.pdf) | Báo cáo giai đoạn thiết kế ban đầu. |
| [Báo cáo kiểm thử nhà cung cấp và đơn nhập](https://github.com/knguyen396/Supply-Chain-Warehouse-Management/blob/826973ee209b5f37fb1c65c46d523174d41629ca/Bao_cao_kiem_thu_nha_cung_cap_va_don_nhap_hang.docx) | Minh chứng kiểm thử theo chức năng. |

Tài liệu Phase 1–2 trong `docs/` gồm [yêu cầu và quy tắc nghiệp vụ](docs/1.%20Introduction%20%26%20Project%20Scope), [mô hình EER và từ điển dữ liệu](docs/2.Database%20Design%20%28ISOIEC%2019505%2CIE%20Standards%29), [lược đồ quan hệ, ràng buộc và chuẩn hóa](docs/3.Logical%20Design%20%26%20Normalization). Báo cáo Word tổng hợp Phase 1–4 cần được đưa vào repository trước khi nộp; bản Word đang lưu ngoài repository nên chưa có đường dẫn tải tại đây.

Dữ liệu giả lập trong [`02_mock_data.sql`](database/02_mock_data.sql) được nạp vào workspace **Demo G3**. File này không tạo tài khoản web. Bản mẫu ban đầu có 115 bản ghi nghiệp vụ; bản mở rộng có 215 bản ghi và được dùng cho demo Railway.

**Bản workspace:** Mỗi doanh nghiệp đăng ký một không gian riêng, có thể có nhiều kho. Người tạo là Admin trong không gian đó. Chín file trong [`database/`](database/) là bộ SQL chính thức cho bản workspace.

## Kiểm thử local trên Windows

**Yêu cầu:** Git, Python 3.10 trở lên và MySQL Server 8.0.16 trở lên. MySQL Workbench chỉ dùng để chạy SQL và xem dữ liệu; không cần mở Workbench khi sử dụng web.

### 1. Lấy mã nguồn và cài thư viện

Các lệnh dưới đây dùng PowerShell trên Windows. Nếu đã clone repo, mở terminal tại thư mục repo thay vì clone lại.

```powershell
git clone https://github.com/knguyen396/Supply-Chain-Warehouse-Management.git
cd Supply-Chain-Warehouse-Management
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

Chỉ sao chép `.env.example` ở lần cài đầu; không ghi đè `.env` đã cấu hình.

### 2. Khởi tạo database

Mở MySQL Workbench và kết nối **MySQL local** (thường là `127.0.0.1:3306`), không chọn kết nối Railway. Dùng tài khoản MySQL có quyền tạo schema, bảng, view và trigger. Mở từng file trong `database/` bằng **File → Open SQL Script**, chạy **toàn bộ** file và xem phần Output trước khi chuyển sang file tiếp theo:

| Thứ tự | File | Tác dụng |
| --- | --- | --- |
| 1 | [`01_schema.sql`](database/01_schema.sql) | Tạo `supply_chain_g3_workspaces`, bảng workspace và 10 bảng nghiệp vụ. |
| 2 | [`02_mock_data.sql`](database/02_mock_data.sql) | Tạo workspace **Demo G3** và nạp dữ liệu nghiệp vụ để test ngay. Chạy một lần trước khi cài trigger. Chỉ bỏ qua nếu muốn test với workspace trống. |
| 3 | [`05_views.sql`](database/05_views.sql) | Tạo hai view với dữ liệu được liên kết theo workspace. |
| 4 | [`07_triggers.sql`](database/07_triggers.sql) | Cài trigger nghiệp vụ có phạm vi workspace. |
| 5 | [`09_app_auth.sql`](database/09_app_auth.sql) | Tạo bảng tài khoản, vai trò trong workspace và phiên đăng nhập. |

Các script dùng tên schema `supply_chain_g3_workspaces`. **Không chạy lại bộ khởi tạo trên schema đã có dữ liệu.** Bộ SQL không chuyển tài khoản hay dữ liệu từ `supply_chain_g3`. Không cần chạy `03`, `04`, `06` hoặc `08` để mở app.

Để lấy ID workspace cho bước tạo tài khoản và kiểm tra đã nạp mẫu, chạy trong Workbench:

```sql
USE supply_chain_g3_workspaces;
SELECT w.workspace_id, w.name,
       (SELECT COUNT(*) FROM warehouse h WHERE h.workspace_id = w.workspace_id) AS warehouses,
       (SELECT COUNT(*) FROM product p WHERE p.workspace_id = w.workspace_id) AS products,
       (SELECT COUNT(*) FROM inventory i WHERE i.workspace_id = w.workspace_id) AS inventory_rows
FROM workspace w
WHERE w.name = 'Demo G3';
```

Kết quả trên bộ mẫu mới nạp: **4 kho, 12 sản phẩm, 32 bản ghi tồn kho** với bộ gốc; **4 kho, 32 sản phẩm, 112 bản ghi tồn kho** nếu file SQL có bộ mở rộng. Giữ lại `workspace_id` ở dòng này.

### 3. Cấu hình kết nối và tạo tài khoản cho Demo G3

Mở `.env` và điền thông tin kết nối của máy bạn theo [`.env.example`](.env.example):

| Biến | Giá trị hoặc ý nghĩa |
| --- | --- |
| `DB_HOST`, `DB_PORT` | Thường là `127.0.0.1` và `3306` khi MySQL chạy local. |
| `DB_NAME` | `supply_chain_g3_workspaces`. |
| `DB_USER`, `DB_PASSWORD` | Tài khoản MySQL cho FastAPI. Tên trong file mẫu không tự tạo tài khoản MySQL. Cấp `SELECT`, `INSERT`, `UPDATE`, `DELETE` trên schema ứng dụng; dùng tài khoản khác để cài schema. |
| `AUTH_SECURE_COOKIE` | Đặt `0` hoặc để trống khi chạy local qua HTTP; đặt `1` trên Railway qua HTTPS. |

Không commit `.env` hoặc mật khẩu lên GitHub. `DB_USER` và `DB_PASSWORD` là thông tin **MySQL**, khác với tên đăng nhập và mật khẩu **website** ở bước tiếp theo. Nếu MySQL local chưa có `warehouse_app`, dùng một tài khoản MySQL local đã được cấp quyền trên schema hoặc nhờ người quản trị MySQL cấp quyền cho tài khoản riêng. Không dùng thông tin MySQL Railway trong `.env` để test local.

Ví dụ tạo tài khoản MySQL local riêng, sau khi đã chạy `01_schema.sql` (chạy trong Workbench bằng tài khoản quản trị MySQL). Thay chuỗi mẫu bằng mật khẩu tự đặt:

```sql
CREATE USER 'warehouse_app'@'127.0.0.1' IDENTIFIED BY 'THAY_BANG_MAT_KHAU_MYSQL_LOCAL';
GRANT SELECT, INSERT, UPDATE, DELETE ON supply_chain_g3_workspaces.*
TO 'warehouse_app'@'127.0.0.1';
```

Chỉ tạo tài khoản một lần. Sau đó điền `DB_USER=warehouse_app` và mật khẩu vừa đặt vào `DB_PASSWORD` trong `.env`. Không dùng mật khẩu ví dụ hoặc ghi nó vào file SQL của repo.

Chạy lệnh sau ở thư mục gốc repo (thay `1` bằng `workspace_id` vừa lấy). Lệnh tạo tài khoản **Admin trong Demo G3 có sẵn**, không tạo workspace mới:

```powershell
.\.venv\Scripts\python.exe -m backend.create_admin --workspace-id 1
```

Nhập một tên chưa dùng, ví dụ `g3_local_demo`, và tự đặt mật khẩu 8–16 ký tự có chữ hoa A–Z, chữ số và ký tự đặc biệt. Khi nhập mật khẩu trong PowerShell, ký tự không hiện trên màn hình; nhập lại để xác nhận. Chờ thông báo **Đã tạo tài khoản admin.**

### 4. Chạy ứng dụng và thử dữ liệu mẫu

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Mở [giao diện local](http://127.0.0.1:8000/), đăng nhập bằng tài khoản vừa tạo và chọn **Demo G3** nếu có nhiều workspace. Giữ PowerShell và MySQL Server chạy; Workbench có thể đóng. [Swagger](http://127.0.0.1:8000/docs) dùng để xem API.

| Kiểm tra | Cách làm | Kết quả mong đợi trên bộ mẫu mới nạp |
| --- | --- | --- |
| Kho và tồn kho | Mở **Kho hàng**, chọn **Xem tồn kho** ở `W001`, tìm `P002`. | Kho `W001` có 55 Mainboard. |
| BOM | Trong **Sản phẩm & BOM**, mở **Xem BOM** của `P001`. | Laptop Kit có các linh kiện như `P002` và `P009`. |
| Tổng tiền đơn nhập | Trong **Đơn nhập hàng**, xem chi tiết `O001`. | Hai dòng chi tiết, tổng 125.000.000. |
| Trigger chuyển kho | Chỉ trên local: mở `SH004`, bắt đầu vận chuyển rồi hoàn tất. | Tồn `P002` ở `W003` giảm 35 → 31 và ở `W001` tăng 55 → 59. Chạy ca này sau các bước chỉ đọc; một chuyến không thể hoàn tất hai lần. |

Nếu muốn xem SQL độc lập với giao diện, mở Workbench và chạy `03_queries.sql`, `04_queries.sql` và `06_queries_8.9.10.sql` để xem 10 kết quả truy vấn. Phần [Kiểm thử và làm việc nhóm](#kiểm-thử-và-làm-việc-nhóm) hướng dẫn thêm cách chạy bộ kiểm thử trigger riêng.

## Triển khai cơ sở dữ liệu

Schema `supply_chain_g3_workspaces` có **14 bảng**: 10 bảng nghiệp vụ, bảng `workspace` và 3 bảng tài khoản, thành viên, phiên đăng nhập. Dữ liệu nghiệp vụ dùng khóa theo workspace. Trigger kiểm soát chuyển trạng thái, đồng bộ tổng tiền đơn nhập, cập nhật tồn khi hoàn tất chuyển kho, xử lý cảnh báo và chặn vòng lặp BOM.

| Script | Mục đích |
| --- | --- |
| [01_schema.sql](database/01_schema.sql) | Tạo schema, bảng nghiệp vụ và ràng buộc. |
| [02_mock_data.sql](database/02_mock_data.sql) | Nạp kho, sản phẩm, tồn, BOM, đơn nhập, chuyến chuyển và cảnh báo mẫu vào Demo G3; không tạo tài khoản web. |
| [03_queries.sql](database/03_queries.sql) | Q1–Q3: phân tích tồn kho. |
| [04_queries.sql](database/04_queries.sql) | Q4–Q7: nhà cung cấp, chuyển kho và BOM. |
| [05_views.sql](database/05_views.sql) | Tạo hai view dùng trong ứng dụng. |
| [06_queries_8.9.10.sql](database/06_queries_8.9.10.sql) | Q8–Q10: sản phẩm chưa đặt, kho có tổng tồn cao nhất và xếp hạng lượng chuyển. |
| [07_triggers.sql](database/07_triggers.sql) | Cài các trigger nghiệp vụ. |
| [08_trigger_tests.sql](database/08_trigger_tests.sql) | Kiểm thử trigger trên schema test và rollback dữ liệu test. |
| [09_app_auth.sql](database/09_app_auth.sql) | Tạo bảng tài khoản, thành viên và phiên đăng nhập. |

### Mười truy vấn phân tích

| Mã | Mục đích | Kỹ thuật chính |
| --- | --- | --- |
| Q1 | Tổng tồn theo sản phẩm, kể cả sản phẩm chưa có bản ghi tồn | LEFT JOIN, SUM, COALESCE |
| Q2 | Tìm vị trí có tồn dưới ngưỡng nhập lại và tính lượng thiếu | JOIN, điều kiện so sánh |
| Q3 | Tính tổng giá trị tồn của mỗi kho theo đơn giá sản phẩm | LEFT JOIN, SUM |
| Q4 | Thống kê số đơn và giá trị mua theo nhà cung cấp, không tính đơn hủy | LEFT JOIN, COUNT, SUM, AVG |
| Q5 | Tìm nhà cung cấp có tổng giá trị mua cao hơn mức trung bình giữa các nhà cung cấp | CTE, truy vấn con |
| Q6 | Đếm chuyến chuyển kho theo kho nguồn và trạng thái | JOIN, GROUP BY |
| Q7 | Duyệt BOM nhiều cấp và tính số lượng quy đổi theo từng đường dẫn | Recursive CTE, JSON |
| Q8 | Tìm sản phẩm chưa từng xuất hiện trong chi tiết đơn nhập | NOT EXISTS |
| Q9 | Tìm kho có tổng lượng tồn lớn nhất, kể cả đồng hạng | CTE, MAX |
| Q10 | Xếp hạng sản phẩm theo lượng đã chuyển trong các chuyến hoàn tất | SUM có điều kiện, RANK |

Hai view không tính vào 10 truy vấn trên:

- `vw_inventory_status`: tình trạng tồn theo kho và sản phẩm, dùng ở trang **Tồn kho**.
- `vw_supplier_order_summary`: thông tin đơn nhập và nhà cung cấp, dùng ở trang **Đơn nhập hàng**.

## Tổng quan API

Danh sách đầy đủ và mẫu request xem tại [Swagger local](http://127.0.0.1:8000/docs). Các route dưới đây là ví dụ:

| Method | Endpoint | Mục đích |
| --- | --- | --- |
| POST | `/api/auth/register` | Tạo workspace mới và tài khoản Admin. |
| POST / GET | `/api/auth/login` / `/api/auth/me` | Đăng nhập / đọc thông tin phiên. |
| POST | `/api/workspaces/switch` | Chuyển sang workspace đã có quyền truy cập. |
| GET | `/api/dashboard` | Xem số liệu tổng quan. |
| GET / POST | `/api/products/{product_id}/bom` | Xem BOM hoặc thêm linh kiện cho sản phẩm. |
| PUT | `/api/inventory/{warehouse_id}/{product_id}` | Cập nhật lượng tồn tại một kho. |
| PATCH | `/api/orders/{record_id}/status` | Chuyển trạng thái đơn nhập. |
| PATCH | `/api/shipments/{record_id}/status` | Chuyển trạng thái chuyến. |
| POST | `/api/import/{kind}` | Xem trước hoặc xác nhận nhập CSV. |

## Triển khai trên Railway

1. Trong cùng một project và environment, tạo dịch vụ MySQL có lưu trữ bền vững và dịch vụ ứng dụng kết nối với GitHub. Để **Root Directory** ở gốc repo vì backend phục vụ trực tiếp các tệp trong `frontend/`.
2. Với schema trống, chạy các script theo thứ tự ở phần **Khởi tạo database** bằng tài khoản cài đặt. Không đưa bộ SQL khởi tạo vào lệnh khởi động. Nếu đã có dữ liệu, sao lưu và kiểm tra cấu trúc schema trước khi áp dụng thay đổi.
3. Trong **Variables** của dịch vụ ứng dụng, cấu hình `DB_HOST` bằng host riêng của dịch vụ MySQL, `DB_PORT` bằng cổng MySQL nội bộ, `DB_USER` và `DB_PASSWORD` bằng tài khoản runtime, `DB_NAME=supply_chain_g3_workspaces` và `AUTH_SECURE_COOKIE=1`. `DB_PORT` không phải `PORT` của website. Không công khai dịch vụ MySQL.
4. Đặt **Start Command** và triển khai ứng dụng:

   ```sh
   python -m uvicorn backend.main:app --host 0.0.0.0 --port "$PORT"
   ```

5. Tạo domain HTTPS cho **dịch vụ ứng dụng**. Kiểm tra trang đăng ký, đăng nhập và một thao tác nghiệp vụ trong workspace test. Khi đổi nhánh hoặc bật tự triển khai, kiểm tra commit hiển thị trong deployment trước khi demo.

Tham khảo [Railway MySQL](https://docs.railway.com/databases/mysql), [Private Networking](https://docs.railway.com/networking/private-networking), [Start Command](https://docs.railway.com/deployments/start-command) và [Public Domains](https://docs.railway.com/networking/domains/working-with-domains).

## Triển khai trên máy chủ Linux

1. Chuẩn bị MySQL riêng cho bản triển khai, dùng lưu trữ bền vững và chỉ cho backend truy cập qua máy cục bộ hoặc mạng riêng. Nạp các script theo thứ tự ở trên nếu schema còn trống. Không mở cổng MySQL ra Internet.
2. Đưa mã nguồn lên máy chủ. Đặt các biến `DB_*` trong cấu hình bí mật của môi trường chạy. `127.0.0.1` chỉ phù hợp nếu MySQL chạy trên cùng máy với FastAPI; nếu MySQL ở máy khác, dùng địa chỉ mạng riêng của nó.
3. Tại thư mục repo trên máy chủ Linux, cài thư viện. Tài khoản local không tự chuyển lên máy chủ; chỉ cần chạy lệnh tạo Admin nếu muốn cấp tài khoản cho workspace Demo đã được nạp sẵn.

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r backend/requirements.txt
   .venv/bin/python -m backend.create_admin --workspace-id 1
   ```

4. Chạy Uvicorn sau reverse proxy HTTPS (máy chủ nhận kết nối web và chuyển tiếp về FastAPI). Lệnh sau dùng khi proxy và FastAPI cùng máy. Cấu hình trình quản lý dịch vụ như systemd để chạy lệnh với cùng thư mục làm việc và biến môi trường sau khi máy khởi động lại.

   ```bash
   .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```

5. Cấu hình proxy chuyển tiếp tên miền HTTPS tới `127.0.0.1:8000` và đặt `AUTH_SECURE_COOKIE=1` trong môi trường FastAPI. Từ thiết bị khác, mở link HTTPS và kiểm tra đăng nhập, Dashboard và một luồng nghiệp vụ bằng dữ liệu demo. Không cần deploy frontend riêng.

## Sử dụng và trình diễn

Form kho dùng danh mục tỉnh/thành phố và phường/xã/đặc khu đóng gói tại `frontend/assets/vietnam-addresses.json`. Nguồn: [Địa Chỉ Việt](https://diachiviet.com/du-lieu-mo/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), bản dữ liệu theo văn bản đến 20/09/2026. Tệp chỉ giữ mã, tên và quan hệ tỉnh–đơn vị cấp xã; ứng dụng không gọi dịch vụ bên ngoài khi nhập địa chỉ.

Admin quản lý danh mục kho, sản phẩm và tài khoản trong workspace của mình. Trong **Sản phẩm & BOM**, mở **Xem BOM → Thêm linh kiện** để chọn sản phẩm cùng workspace và nhập số lượng cho một sản phẩm cha. Quản lý BOM không làm thay đổi tồn kho.

Trong menu **Tài khoản**, Admin có thể tạo nhân viên và gán vai trò. Nhân viên kho chỉnh tồn và theo dõi cảnh báo; nhân viên mua hàng quản lý nhà cung cấp và đơn nhập; nhân viên vận chuyển quản lý chuyến hàng. Cảnh báo tự đóng khi tồn đạt ngưỡng nhập lại, không có thao tác đóng thủ công. Đổi vai trò kết thúc các phiên đang dùng workspace đó.

Ứng dụng kiểm tra sức chứa theo tổng số lượng của tất cả sản phẩm trong từng kho. Cập nhật tồn, nhập CSV hoặc hoàn tất chuyển kho không được làm vượt sức chứa; cũng không thể giảm sức chứa xuống dưới tổng tồn hiện tại.

Tên kho và tên nhà cung cấp không được trùng trong cùng workspace ngay cả khi mã khác. Backend bỏ khoảng trắng đầu/cuối và không phân biệt chữ hoa/thường khi so tên. Kho và nhà cung cấp ở các workspace khác vẫn có thể dùng cùng tên. Kiểm tra sức chứa và tên trùng thực hiện ở API; thao tác SQL trực tiếp không đi qua các kiểm tra này.

Email, số điện thoại và địa chỉ nhà cung cấp đều bắt buộc. API kiểm tra email, số điện thoại 10–15 chữ số (có thể có dấu `+` đầu) và địa chỉ tối đa 4.000 ký tự. Mỗi dòng đơn nhập nhận số nguyên 1–10.000; sức chứa, tồn nhập trực tiếp, ngưỡng nhập lại và lượng chuyển kho có mức tối đa 100.000 theo từng trường.

Trong **Kho hàng**, **Sản phẩm** và **Tồn kho**, Admin chọn **Nhập CSV**. Có thể tải mẫu hoặc ghép các cột trong file khác mẫu, xem trước và xác nhận. Chỉ hỗ trợ CSV UTF-8 tối đa 1 MB và 2.000 dòng. Nhập kho và sản phẩm trước tồn kho; không ghi `workspace_id` vào file. Nếu có dòng lỗi hoặc mã trùng, không ghi dòng nào và không ghi đè dữ liệu. Đơn giá dùng dạng số thập phân, ví dụ `250000.50`, không kèm dấu phân nhóm hoặc ký hiệu tiền tệ.

1. Trên bộ dữ liệu mới, đăng nhập bằng tài khoản có quyền vận chuyển. Mở **Tồn kho**, ghi lại tồn của `P002` ở kho `W003` và `W001`.
2. Mở chuyến nháp `SH004`, bấm **Bắt đầu vận chuyển** rồi **Hoàn tất chuyển kho**. Mở lại **Tồn kho**: `P002` giảm 4 ở `W003` và tăng 4 ở `W001`.
3. Tạo chuyến khác có một dòng vượt tồn kho nguồn. Khi hoàn tất, app phải báo lỗi, chuyến vẫn đang vận chuyển và tồn ở cả hai kho không đổi.
4. Với tài khoản có quyền mua hàng, tạo đơn nhập nháp rồi thử thêm, sửa và xóa chi tiết. Đối chiếu tổng tiền sau mỗi thao tác.

API bảo vệ bằng cookie phiên. Các yêu cầu ghi, gồm đăng nhập và đăng xuất, cần header `X-G3-Request: 1`; giao diện tự thêm header này.

### Quyền trong workspace

| Vai trò | Quyền ghi chính |
| --- | --- |
| Admin | Quản lý nghiệp vụ, danh mục, tài khoản, vai trò và nhập CSV. |
| Nhân viên kho | Điều chỉnh tồn kho. |
| Nhân viên mua hàng | Quản lý nhà cung cấp, đơn nhập và chi tiết đơn. |
| Nhân viên vận chuyển | Quản lý chuyến và chi tiết chuyển kho. |

Các vai trò chỉ thao tác trong workspace đang được chọn. Quyền đọc có thể rộng hơn quyền ghi; kiểm tra quyền được thực thi ở backend, không chỉ ẩn nút trên giao diện. Tài khoản MySQL của backend là lớp quyền riêng, không phải tài khoản của từng nhân viên.

## Kiểm thử và làm việc nhóm

- **Truy vấn SQL:** Chạy các file `03`, `04`, `06` để xem 10 truy vấn. Mặc định chúng chọn workspace **Demo G3**; có thể đặt `SET @workspace_id = 2;` trong cùng kết nối và thay `2` bằng mã workspace cần xem. Đây là các script chạy thủ công bằng tài khoản MySQL, không phải phần phân quyền của API.
- **Kiểm thử trigger:** Chỉ trên MySQL test có dữ liệu **Demo G3** mới nạp, đặt `SET @g3_allow_test_writes = 1;` trong cùng kết nối rồi chạy [`08_trigger_tests.sql`](database/08_trigger_tests.sql). Các ca ghi dữ liệu dùng transaction và rollback. Không chạy trên Railway demo.
- **API tích hợp:** Khởi động app local trỏ đến MySQL test riêng đã cài schema, views, triggers và bảng tài khoản. Không cần nạp Demo G3 hay tạo sẵn Admin: mỗi bài test tự đăng ký một workspace, tạo tài khoản và nạp dữ liệu cần dùng qua API. Đặt `G3_TEST_URL` theo cổng local của app và chủ động cho phép ghi:

  ```powershell
  $env:G3_TEST_URL = "http://127.0.0.1:8000"
  $env:G3_INTEGRATION_TEST_WRITES = "1"
  .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_integration.py -v
  ```

  Chạy lại được mà không cần reset giữa các lần. Workspace và tài khoản thử vẫn còn trong MySQL sau khi chạy, nên chỉ dùng database test có thể tạo lại. Không kết nối app test tới Railway hoặc dữ liệu cần giữ. Nếu không bật biến cho phép ghi, bộ test sẽ được bỏ qua.
- **Workspace và CSV:** Đặt `G3_WORKSPACE_TEST_URL` trỏ tới app kiểm thử rồi chạy `python -m unittest discover -s tests -p test_workspaces.py`. Để chạy thêm kiểm tra khóa ngoại và BOM trực tiếp, đặt `G3_WORKSPACE_TEST_SQL=1` và trỏ `DB_*` tới đúng schema kiểm thử mà app đang dùng. Có thể chạy test trình duyệt `node tests/workspace_browser.mjs` với `G3_WORKSPACE_TEST_URL` và `G3_TEST_CHROME_URL` trỏ tới Chrome test có bật remote debugging trong profile riêng.
- **Git:** Mỗi thành viên dùng MySQL local của mình, sửa trên nhánh riêng và mở Pull Request để thành viên khác kiểm tra trước khi merge vào `main`.

Lượt xác minh local cho bản Workspace đã ghi nhận **27/27 kiểm tra SQL** và **17/17 bài kiểm thử API** đạt. Đây là kết quả trên môi trường kiểm thử riêng, không phải xác nhận cho Railway hoặc cho mọi commit về sau.

## Xử lý lỗi thường gặp

| Hiện tượng | Kiểm tra |
| --- | --- |
| Không kết nối được MySQL | Kiểm tra server đã chạy, `DB_HOST` và `DB_PORT` đúng. Cổng từ tunnel chỉ dùng khi kết nối qua tunnel. |
| `Access denied` | Kiểm tra tài khoản và mật khẩu MySQL trong `.env` hoặc Variables; không dùng mật khẩu đăng nhập web. |
| `Unknown database`, thiếu bảng hoặc view | Kiểm tra `DB_NAME` và thứ tự khởi tạo; không chạy lại toàn bộ script nếu schema đã có dữ liệu. |
| Đăng nhập được nhưng không thấy dữ liệu demo | Kiểm tra workspace đang chọn và tài khoản có membership trong **Demo G3**. |
| Giao diện Railway không có tính năng mới | Kiểm tra nhánh và commit của deployment; nếu đúng commit, tải lại trang bỏ qua cache. |

## Các giai đoạn đồ án

| Phase | Nội dung |
| --- | --- |
| 1 | Mục tiêu, yêu cầu, quy tắc nghiệp vụ và phạm vi hệ thống. |
| 2 | EER, lược đồ quan hệ, từ điển dữ liệu và chuẩn hóa. |
| 3 | DDL, dữ liệu mẫu, truy vấn, view, trigger và kiểm thử SQL. |
| 4 | Tích hợp web, phân quyền, kiểm thử nghiệp vụ, triển khai và trình diễn. |

## Thành viên

| Họ và tên | Mã số sinh viên | GitHub | Công việc | Truy vấn phụ trách |
| --- | --- | --- | --- | --- |
| Phạm Cao Gia Khang | N24DECE076 | [giakhangcd](https://github.com/giakhangcd) | Viết schema và dữ liệu mẫu; tích hợp ứng dụng; phụ trách đăng nhập, phân quyền và kho; triển khai Railway, phân công và tổng hợp công việc. | Q1–Q2 |
| Nguyễn Gia Kiệt | N24DECE079 | [knguyen396](https://github.com/knguyen396) | Viết view và truy vấn SQL; phụ trách nhà cung cấp, đơn nhập hàng và đồng bộ tổng tiền; làm tài liệu. | Q3–Q5 |
| Vũ Hoàng Khang | N24DECE077 | [hkang263](https://github.com/hkang263) | Viết truy vấn báo cáo SQL; phụ trách trang Tổng quan, tồn kho và cảnh báo nhập hàng. | Q6–Q8 |
| Trương Tuấn Huy | N22DCDK032 | [tuanhuy060](https://github.com/tuanhuy060) | Viết trigger và kịch bản kiểm thử SQL; phụ trách chuyển kho và cấu trúc sản phẩm (BOM). | Q9–Q10 |

Phân công truy vấn ở bảng trên dùng cho kiểm thử và trình diễn; các file SQL vẫn giữ nguyên.

