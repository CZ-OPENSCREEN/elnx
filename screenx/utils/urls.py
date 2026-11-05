from types import ModuleType
from typing import Any, Callable, Iterable

from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponseBase
from django.urls import URLPattern, URLResolver, resolve, reverse
from django.urls import path as dj_path
from django.urls import re_path as dj_re_path

from screenx.middleware import get_current_request

"""
Improved url function with permission implemented
"""

type Perm = str | Iterable[str] | None
type UserPerm = Callable[[HttpRequest], bool]
# view or result of urls.include(...)
type DjangoView = Callable[..., HttpResponseBase] | tuple[Iterable[URLPattern | URLResolver], str | None, str | None]


def path(route: str,
         view: DjangoView,
         kwargs: dict[str, Any] | None = None,
         name: str | None = None,
         perm: Perm = None,
         user_perm: UserPerm | None = None,
) -> URLPattern | URLResolver:
    return dj_path(route,
                   login_permission_decorator(view, perm=perm, user_perm=user_perm),
                   kwargs,
                   name)


def re_path(regex: str,
            view: DjangoView,
            kwargs: dict[str, Any] | None = None,
            name: str | None = None,
            perm: Perm = None,
            user_perm: UserPerm | None = None,
) -> URLPattern | URLResolver:
    return dj_re_path(regex,
                      login_permission_decorator(view, perm=perm, user_perm=user_perm),
                      kwargs,
                      name)


def user_view_permission(user,
                         path: str | None = None,
                         name: str | None = None,
                         args: Iterable | None = None,
                         kwargs: dict | None = None,
) -> bool:
    """If desired url was created with url / path / re_path functions above, check if given user has acces to it"""
    if not (name or path):
        raise ValueError("Either view name or path must be given")
    if name:
        path = reverse(name, args=args, kwargs=kwargs or {})
    view_func = resolve(path).func

    if getattr(view_func, "login_required", False) and not user.is_authenticated:
        return False

    permissions = getattr(view_func, "permissions", None)
    if permissions:
        if not user.has_perms(view_func.permissions):
            return False
    if (user_perms := getattr(view_func, "user_permission", None)):
        return user_perms(user)
    return True


def decorate_subpatterns(patterns: Iterable[URLPattern | URLResolver],
                         perm: Perm = None,
                         user_perm: UserPerm | None = None,
) -> list[URLPattern | URLResolver]:
    res: list[URLPattern | URLResolver] = []
    for pattern in patterns:
        if isinstance(pattern, URLPattern):
            res.append(URLPattern(
                pattern.pattern,
                login_permission_decorator(pattern.callback, perm=perm, user_perm=user_perm),
                pattern.default_args,
                pattern.name,
            ))
        elif isinstance(pattern, URLResolver):
            res.append(URLResolver(
                pattern.pattern,
                decorate_subpatterns(pattern.url_patterns, perm, user_perm),
                pattern.default_kwargs,
                pattern.app_name,
                pattern.namespace
            ))
        else:
            res.append(pattern)
    return res

def _norm_perm(perm: Perm) -> tuple[str, ...]:
    match perm:
        case None:  return ()
        case str(): return (perm,)
        case _:     return tuple(perm)

def login_permission_decorator(view: DjangoView,
                               perm: Perm,
                               user_perm: UserPerm | None,
                               login_url: str | None = None
) -> DjangoView:
    """
    This decorator first check if you are logged in. If not it redirect you to login page.
    Secondly it check you for permissions and raises error if that check fails.
    """
    perms = _norm_perm(perm)

    def check(user):
        if not user.is_authenticated:
            return False
        if user.has_perms(perms)  and  (user_perm is None or user_perm(get_current_request())):
            return True
        raise PermissionDenied("You don't have permission to access this page.")

    actual_decorator = user_passes_test(check, login_url=login_url)
    if isinstance(view, tuple):
        # include(...) result
        urlconf, app_name, namespace = view
        if isinstance(urlconf, ModuleType):
            urlconf = urlconf.urlpatterns
        return (decorate_subpatterns(urlconf, perms, user_perm), app_name, namespace)

    assert view
    ret = actual_decorator(view)

    # merge current perms and new perms
    current_perms = getattr(ret, "permissions", ())
    ret.permissions = tuple(set(current_perms) | set(perms))  # pyrefly: ignore[missing-attribute]

    if getattr(ret, "user_permission", None) is None:
        ret.user_permission = user_perm  # pyrefly: ignore[missing-attribute]
    ret.login_required = True  # pyrefly: ignore[missing-attribute]
    return ret
