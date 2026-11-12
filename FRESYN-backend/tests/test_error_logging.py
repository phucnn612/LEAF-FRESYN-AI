import logging
import socket
import threading
import time
from urllib.error import HTTPError
from urllib.request import urlopen

from fastapi import BackgroundTasks, FastAPI
import pytest
from sqlalchemy.exc import DataError
import uvicorn

from app.api_errors import register_error_handlers

PRIVATE = "CSV_PRIVATE_MARKER_8fd3"


@pytest.mark.parametrize("database_error", [False, True])
@pytest.mark.parametrize("after_response", [False, True])
def test_uvicorn_logs_do_not_disclose_unexpected_error(database_error, after_response, caplog):
    """TestClient alone does not exercise Uvicorn's exception traceback logger."""
    app = FastAPI()
    register_error_handlers(app)

    def fail():
        if database_error:
            raise DataError("INSERT private SQL", {"product_code": PRIVATE}, Exception(PRIVATE))
        raise RuntimeError(PRIVATE)

    @app.get("/failure")
    def failure(background: BackgroundTasks):
        if after_response:
            background.add_task(fail)
            return {"accepted": True}
        fail()

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_config=None, access_log=False, lifespan="off"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    with caplog.at_level(logging.ERROR):
        thread.start()
        try:
            deadline = time.monotonic() + 5
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(.01)
            assert server.started
            url = f"http://127.0.0.1:{port}/failure"
            if after_response:
                with urlopen(url, timeout=5) as response:
                    assert response.status == 200
                    assert response.read() == b'{"accepted":true}'
            else:
                with pytest.raises(HTTPError) as error:
                    urlopen(url, timeout=5)
                assert error.value.code == 500
                with error.value as response:
                    body = response.read().decode()
                assert '"code":"internal_error"' in body and PRIVATE not in body
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            sock.close()
    assert not thread.is_alive()
    assert any(record.name == "uvicorn.error" and record.exc_info for record in caplog.records)
    assert PRIVATE not in caplog.text and "INSERT private SQL" not in caplog.text
