"""Explicit store setup: python -m app.init_store --name ... --timezone ..."""

import argparse

from app.database import engine
from app.services.stores import create_store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--timezone", required=True)
    args = parser.parse_args()
    try:
        store_id = create_store(engine, name=args.name, timezone=args.timezone)
    except ValueError as error:
        parser.error(str(error))
    print(f"Đã tạo cửa hàng. Cấu hình STORE_ID={store_id} rồi khởi động lại API.")


if __name__ == "__main__":
    main()
