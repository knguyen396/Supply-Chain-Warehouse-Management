import argparse
from getpass import getpass

from pymysql.err import IntegrityError
from pydantic import ValidationError

from .auth import NewUser, password_hash
from .database import session


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-id", required=True, type=int)
    args = parser.parse_args()
    username = input("Tên đăng nhập admin: ").strip()
    password = getpass("Mật khẩu (8–16 ký tự, có chữ hoa, số và ký tự đặc biệt): ")
    if password != getpass("Nhập lại mật khẩu: "):
        raise SystemExit("Hai mật khẩu chưa khớp.")
    try:
        account = NewUser(username=username, password=password, role="admin")
    except ValidationError:
        raise SystemExit("Tên đăng nhập hoặc mật khẩu không đúng định dạng.") from None
    hashed = password_hash(account.password)
    try:
        with session() as cursor:
            cursor.execute("SELECT workspace_id FROM workspace WHERE workspace_id = %s", (args.workspace_id,))
            if cursor.fetchone() is None:
                raise SystemExit("Không tìm thấy workspace.")
            cursor.execute("INSERT INTO app_user (username, password_hash) VALUES (%s, %s)",
                           (account.username.lower(), hashed))
            cursor.execute("INSERT INTO workspace_member (workspace_id, user_id, role) VALUES (%s, %s, 'admin')",
                           (args.workspace_id, cursor.lastrowid))
    except IntegrityError:
        raise SystemExit("Tên đăng nhập đã tồn tại.") from None
    print("Đã tạo tài khoản admin.")


if __name__ == "__main__":
    main()
