from rest_framework import exceptions
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response

    code = getattr(exc, "default_code", "error")
    response_detail = (
        response.data.get("detail") if isinstance(response.data, dict) else None
    )
    detail = getattr(exc, "detail", response_detail)
    message = str(detail) if detail is not None else "Request failed."
    if isinstance(exc, exceptions.NotFound) or response.status_code == 404:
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
