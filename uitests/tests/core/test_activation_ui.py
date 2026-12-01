"""
Playwright UI tests for the user activation (activation key) flow

Covers the /activate/<activation_key> page rendered by
views_users.ScreenxActivationView: valid keys show the activation
form, invalid/expired keys show an error banner, and submitting the
form activates the account and logs the user in.
"""
import pytest
from playwright.sync_api import Page, expect
from pytest_django.live_server_helper import LiveServer

from screenx.models import User
from screenx.tests.test_activation import make_activation_key
from screenx.utils import fail_if_none

# passes all AUTH_PASSWORD_VALIDATORS (and the mocked breach check)
NEW_PASSWORD = "n0t-So-s3cret-pass-test"  # noqa: S105


def create_invited_user(username="invitee", email="invitee@example.com") -> User:
    """Create a user the same way the invite flow does: inactive, no password."""
    user = User(username=username, email=email, is_active=False)
    user.save()
    return user


@pytest.mark.django_db
def test_activation_page_with_valid_key(page: Page, live_server: LiveServer):
    user = create_invited_user()
    key = make_activation_key(user.username)

    page.goto(f"/activate/{key}")
    page.wait_for_load_state("networkidle")

    # the activation form is shown, pre-filled with the invited user's e-mail
    email_input = page.locator('input[name="email"]')
    expect(email_input).to_be_visible()
    expect(email_input).to_have_value(fail_if_none(user.email))
    # e-mail is read-only, the user cannot change it
    expect(email_input).not_to_be_editable()

    for field in ("username", "password1", "password2"):
        expect(page.locator(f'input[name="{field}"]')).to_be_visible()
    expect(page.get_by_role("button", name="Submit")).to_be_visible()

    # just opening the page must not activate the account
    user.refresh_from_db()
    assert not user.is_active


@pytest.mark.django_db
def test_activation_page_with_garbage_key(page: Page, live_server: LiveServer):
    create_invited_user()

    page.goto("/activate/not-a-valid-key")
    page.wait_for_load_state("networkidle")

    banner = page.locator(".q-banner")
    expect(banner).to_be_visible()
    expect(banner).to_contain_text("The activation key you provided is invalid.")
    # no activation form is rendered
    expect(page.locator('input[name="username"]')).to_have_count(0)


@pytest.mark.django_db
def test_activation_page_with_expired_key(page: Page, live_server: LiveServer):
    user = create_invited_user()

    # ACCOUNT_ACTIVATION_DAYS is 30, sign with a 40 days old timestamp
    key = make_activation_key(user.username, age_days=40)
    page.goto(f"/activate/{key}")
    page.wait_for_load_state("networkidle")

    banner = page.locator(".q-banner")
    expect(banner).to_be_visible()
    expect(banner).to_contain_text("This account has expired.")
    expect(page.locator('input[name="username"]')).to_have_count(0)


@pytest.mark.django_db
def test_activation_form_submit_activates_user(
    page: Page, live_server: LiveServer, settings
):
    # keep the password breach validator offline
    settings.PWNED_PASSWORDS_MOCK = True

    user = create_invited_user()
    key = make_activation_key(user.username)

    page.goto(f"/activate/{key}")
    page.wait_for_load_state("networkidle")

    page.fill('input[name="username"]', "activated-user")
    page.fill('input[name="password1"]', NEW_PASSWORD)
    page.fill('input[name="password2"]', NEW_PASSWORD)
    page.get_by_role("button", name="Submit").click()

    # on success the app redirects to the profile page
    page.wait_for_url("**/profile*", timeout=10000)

    user.refresh_from_db()
    assert user.is_active
    assert user.username == "activated-user"
    assert user.check_password(NEW_PASSWORD)

    # the user was logged in by the activation view: the profile form
    # is pre-filled with the new account data
    expect(page.locator('input[name="username"]')).to_have_value("activated-user")
    expect(page.locator('input[name="email"]')).to_have_value(fail_if_none(user.email))


@pytest.mark.django_db
def test_activation_form_password_mismatch(page: Page, live_server: LiveServer):
    user = create_invited_user()
    key = make_activation_key(user.username)

    page.goto(f"/activate/{key}")
    page.wait_for_load_state("networkidle")

    page.fill('input[name="username"]', "activated-user")
    page.fill('input[name="password1"]', NEW_PASSWORD)
    page.fill('input[name="password2"]', "something-else")
    page.get_by_role("button", name="Submit").click()

    # form error is shown on the password2 field, no redirect happens
    page.wait_for_timeout(1000)
    expect(page.locator(".q-banner")).to_have_count(0)
    error = page.locator(".q-field--error", has_text="The two password fields")
    expect(error).to_be_visible()

    user.refresh_from_db()
    assert not user.is_active
