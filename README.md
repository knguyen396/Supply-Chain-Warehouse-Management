# Supply Chain & Warehouse Logistics Network Management System

Đồ án **Cơ sở dữ liệu (INT1313)** · **Nhóm G3** · **Học kỳ 1, năm học 2026–2027**

- **Mã lớp học phần:** Cần điền theo danh sách lớp chính thức trước khi nộp.
- **Repository:** [Supply-Chain-Warehouse-Management](https://github.com/knguyen396/Supply-Chain-Warehouse-Management)

Hệ thống quản lý tồn kho nhiều kho, đơn nhập từ nhà cung cấp, chuyển hàng giữa các kho, cấu trúc sản phẩm nhiều cấp (BOM) và cảnh báo nhập hàng. FastAPI phục vụ giao diện HTML/CSS/JavaScript và REST API trên cùng địa chỉ. MySQL lưu dữ liệu, kiểm tra ràng buộc và chạy trigger cho các nghiệp vụ như đồng bộ tổng tiền đơn nhập và cập nhật tồn kho khi hoàn tất chuyển hàng.

## Thành viên

| Họ và tên | Mã số sinh viên | GitHub |
| --- | --- | --- |
| Phạm Cao Gia Khang | N24DECE076 | [giakhangcd](https://github.com/giakhangcd) |
| Nguyễn Gia Kiệt | N24DECE079 | [knguyen396](https://github.com/knguyen396) |
| Vũ Hoàng Khang | N24DECE077 | [hkang263](https://github.com/hkang263) |

## Mã nguồn, tài liệu và dữ liệu

| Vị trí | Nội dung |
| --- | --- |
| [`backend/`](backend/) | FastAPI, kết nối MySQL, API nghiệp vụ, đăng nhập, phân quyền và công cụ tạo Admin. |
| [`frontend/`](frontend/) | Giao diện quản lý kho bằng HTML, CSS và JavaScript. |
| [`database/`](database/) | Schema, dữ liệu mẫu, 10 truy vấn phân tích, views, triggers và kiểm thử SQL. |
| [`tests/`](tests/) | Kiểm thử tích hợp API với MySQL, gồm xác thực, phân quyền, đơn nhập và chuyển kho. |
| [`docs/`](docs/) | Yêu cầu nghiệp vụ, sơ đồ EER, ánh xạ lược đồ, Data Dictionary và chứng minh chuẩn hóa. |
| [Báo cáo Phase 1](REPORT%20PHASE%201_G3.pdf) | Báo cáo giai đoạn thiết kế ban đầu. |

**Bản workspace:** Mỗi doanh nghiệp đăng ký một không gian riêng, có thể có nhiều kho. Người tạo là Admin trong không gian đó. Chín file trong [`database/`](database/) là bộ SQL chính thức cho bản workspace.

## Cài đặt và chạy local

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

Trên MySQL Server của bạn, dùng tài khoản có quyền tạo schema, bảng, view và trigger. Chạy các file sau từ `database/` trên schema mới:

| Thứ tự | File | Tác dụng |
| --- | --- | --- |
| 1 | [`01_schema.sql`](database/01_schema.sql) | Tạo `supply_chain_g3_workspaces`, bảng workspace và 10 bảng nghiệp vụ. |
| 2 | [`02_mock_data.sql`](database/02_mock_data.sql) | Tùy chọn: tạo workspace **Demo G3** và nạp dữ liệu giả lập. Nếu dùng, chạy một lần trước khi cài trigger. |
| 3 | [`05_views.sql`](database/05_views.sql) | Tạo hai view với dữ liệu được liên kết theo workspace. |
| 4 | [`07_triggers.sql`](database/07_triggers.sql) | Cài trigger nghiệp vụ có phạm vi workspace. |
| 5 | [`09_app_auth.sql`](database/09_app_auth.sql) | Tạo bảng tài khoản, vai trò trong workspace và phiên đăng nhập. |

Các script dùng tên schema `supply_chain_g3_workspaces`. **Không chạy lại bộ khởi tạo trên schema đã có dữ liệu.** Bộ SQL mới không tự chuyển tài khoản hay dữ liệu từ `supply_chain_g3`. Trên Railway, khởi tạo schema mới trước, thử đăng nhập và nghiệp vụ với bản Workspace, rồi mới chuyển website chính sang schema mới. Giữ schema cũ để dự phòng và sao lưu dữ liệu cần giữ.

Với database hiện có, chạy [`10_order_quantity_limit.sql`](database/10_order_quantity_limit.sql) sau khi xác nhận mọi `order_quantity` trong `supplier_order_detail` đều từ 1 đến 10.000.

Với database hiện có, chạy [`11_supplier_phone_number.sql`](database/11_supplier_phone_number.sql) sau khi đảm bảo các giá trị `phone_number` hiện tại đều là 11 chữ số. Script có truy vấn kiểm tra trước khi đổi cột thành `VARCHAR(11) NOT NULL` và thêm ràng buộc định dạng.

Với database hiện có, sau khi đảm bảo tên supplier không trùng và không có khoảng trắng thừa ở đầu/cuối, chạy [`12_supplier_name_constraints.sql`](database/12_supplier_name_constraints.sql) để thêm ràng buộc tên không rỗng và duy nhất.

Với database hiện có, chạy [`13_supplier_email_required.sql`](database/13_supplier_email_required.sql) sau khi mọi supplier đã có email hợp lệ không chứa khoảng trắng.

Với database hiện có, chạy [`14_supplier_address_constraints.sql`](database/14_supplier_address_constraints.sql) sau khi mọi địa chỉ supplier đạt giới hạn 100 ký tự và chỉ dùng chữ, số, dấu cách, `, . / - #` trên một dòng.

Với database hiện có, chạy [`15_supplier_phone_unique.sql`](database/15_supplier_phone_unique.sql) sau khi xác nhận không có số điện thoại supplier bị trùng.

### 3. Cấu hình và tạo workspace đầu tiên

Mở `.env` và điền thông tin kết nối của máy bạn theo [`.env.example`](.env.example):

| Biến | Giá trị hoặc ý nghĩa |
| --- | --- |
| `DB_HOST`, `DB_PORT` | Thường là `127.0.0.1` và `3306` khi MySQL chạy local. |
| `DB_NAME` | `supply_chain_g3_workspaces`. |
| `DB_USER`, `DB_PASSWORD` | Tài khoản MySQL cho FastAPI. Tên trong file mẫu không tự tạo tài khoản MySQL. Cấp `SELECT`, `INSERT`, `UPDATE`, `DELETE` trên schema ứng dụng; dùng tài khoản khác để cài schema. |
| `AUTH_SECURE_COOKIE` | Có thể bỏ qua khi chạy local qua HTTP; đặt `1` khi chạy qua HTTPS. |

Không commit `.env` hoặc mật khẩu lên GitHub. Tài khoản MySQL khác với tài khoản đăng nhập website. Người dùng mới không cần chạy lệnh: trên trang đăng nhập, chọn **Đăng ký workspace riêng** để tạo tài khoản Admin cho một workspace trống.

Riêng workspace **Demo G3** đã nạp bằng SQL, nếu muốn đăng nhập thì xác định mã workspace bằng `SELECT workspace_id, name FROM workspace;` rồi chạy lệnh sau (thay `1` bằng mã thực tế):

```powershell
.\.venv\Scripts\python.exe -m backend.create_admin --workspace-id 1
```

Nhập tên đăng nhập và mật khẩu ít nhất 12 ký tự. Script băm mật khẩu và lưu tài khoản với vai trò Admin. Sau đó chạy ứng dụng:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Mở [giao diện](http://127.0.0.1:8000/) hoặc [Swagger](http://127.0.0.1:8000/docs). Giữ terminal chạy trong lúc sử dụng; nhấn `Ctrl+C` để dừng FastAPI.

## Triển khai trên máy chủ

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

Admin quản lý danh mục kho, sản phẩm và tài khoản trong workspace của mình. Trong menu **Tài khoản**, Admin có thể tạo nhân viên và gán vai trò. Nhân viên kho chỉnh tồn và xử lý cảnh báo; nhân viên mua hàng quản lý nhà cung cấp và đơn nhập; nhân viên vận chuyển quản lý chuyến hàng. Đổi vai trò kết thúc các phiên đang dùng workspace đó.

Trong **Kho hàng**, **Sản phẩm** và **Tồn kho**, Admin chọn **Nhập CSV**. Có thể tải mẫu hoặc ghép các cột trong file khác mẫu, xem trước và xác nhận. Chỉ hỗ trợ CSV UTF-8 tối đa 1 MB và 2.000 dòng. Nhập kho và sản phẩm trước tồn kho; không ghi `workspace_id` vào file. Nếu có dòng lỗi hoặc mã trùng, không ghi dòng nào và không ghi đè dữ liệu. Đơn giá dùng dạng số thập phân, ví dụ `250000.50`, không kèm dấu phân nhóm hoặc ký hiệu tiền tệ.

1. Trên bộ dữ liệu mới, đăng nhập bằng tài khoản có quyền vận chuyển. Mở **Tồn kho**, ghi lại tồn của `P002` ở kho `W003` và `W001`.
2. Mở chuyến nháp `SH004`, bấm **Bắt đầu vận chuyển** rồi **Hoàn tất chuyển kho**. Mở lại **Tồn kho**: `P002` giảm 4 ở `W003` và tăng 4 ở `W001`.
3. Tạo chuyến khác có một dòng vượt tồn kho nguồn. Khi hoàn tất, app phải báo lỗi, chuyến vẫn đang vận chuyển và tồn ở cả hai kho không đổi.
4. Với tài khoản có quyền mua hàng, tạo đơn nhập nháp rồi thử thêm, sửa và xóa chi tiết. Đối chiếu tổng tiền sau mỗi thao tác.

API bảo vệ bằng cookie phiên. Các yêu cầu ghi, gồm đăng nhập và đăng xuất, cần header `X-G3-Request: 1`; giao diện tự thêm header này.

## Kiểm thử và làm việc nhóm

- **Truy vấn SQL:** Chạy các file `03`, `04`, `06` để xem 10 truy vấn. Mặc định chúng chọn workspace **Demo G3**; có thể đặt `SET @workspace_id = 2;` trong cùng kết nối và thay `2` bằng mã workspace cần xem. Đây là các script chạy thủ công bằng tài khoản MySQL, không phải phần phân quyền của API.
- **Kiểm thử trigger:** Chỉ trên MySQL test có dữ liệu **Demo G3** mới nạp, đặt `SET @g3_allow_test_writes = 1;` trong cùng kết nối rồi chạy [`08_trigger_tests.sql`](database/08_trigger_tests.sql). Các ca ghi dữ liệu dùng transaction và rollback. Không chạy trên Railway demo.
- **API:** Khởi động app trỏ đến database test riêng. Đặt `G3_TEST_ADMIN_USERNAME` và `G3_TEST_ADMIN_PASSWORD` trong môi trường terminal; đặt `G3_TEST_URL` nếu app không chạy ở địa chỉ mặc định `http://127.0.0.1:8000`. Sau đó chạy:

  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests
  ```

  Bộ test có ghi dữ liệu. Dùng database riêng có thể tạo lại; không chạy trên bản demo đang dùng chung hoặc dữ liệu cần giữ. Nếu thiếu tài khoản kiểm thử, bộ test sẽ bị bỏ qua, không phải đã vượt qua.
- **Workspace và CSV:** Đặt `G3_WORKSPACE_TEST_URL` trỏ tới app kiểm thử rồi chạy `python -m unittest discover -s tests -p test_workspaces.py`. Để chạy thêm kiểm tra khóa ngoại và BOM trực tiếp, đặt `G3_WORKSPACE_TEST_SQL=1` và trỏ `DB_*` tới đúng schema kiểm thử mà app đang dùng. Có thể chạy test trình duyệt `node tests/workspace_browser.mjs` với `G3_WORKSPACE_TEST_URL` và `G3_TEST_CHROME_URL` trỏ tới Chrome test có bật remote debugging trong profile riêng.
- **Git:** Mỗi thành viên dùng MySQL local của mình, sửa trên nhánh riêng và mở Pull Request để thành viên khác kiểm tra trước khi merge vào `main`.
