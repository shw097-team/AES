from app.greeter import greet


def test_greet():
    assert greet("AES") == "hello AES"
