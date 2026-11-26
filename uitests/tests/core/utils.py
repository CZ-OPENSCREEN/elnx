from screenx.models import User
from django.test import Client
from playwright.sync_api import BrowserContext


def playwright_forcelogin(context: BrowserContext, client: Client, user: User):
    client.force_login(user)
    # print([*client.cookies.items()])
    context.add_cookies([
        {"name": name, "value": cookie.value, "domain": "localhost", "path": "/"}
        for name, cookie in client.cookies.items()
    ])
