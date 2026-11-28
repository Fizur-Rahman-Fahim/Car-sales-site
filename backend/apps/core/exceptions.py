from rest_framework import exceptions
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response

    code = getattr(exc, "default_code", "error")
    message = str(exc.detail) if hasattr(exc.detail, "__str__") else "Request failed."
    if isinstance(exc, exceptions.NotFound):
        code = "not_found"
        message = "Resource not found."

    response.data = {
        "error": {
            "code": code,
            "message": message,
            "details": response.data,
        }
    }
    return response
