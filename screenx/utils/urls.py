from screenx.middleware import get_current_request

from types import ModuleType

from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied
from django.urls import reverse, resolve, URLPattern, URLResolver


"""
Improved url function with permission implemented
"""


from django.urls import path as dj_path, re_path as dj_re_path

def path(route, view, kwargs=None, name=None, perm=None, user_perm=None):
    return dj_path(
        route, login_permission_decorator(view, path, perm, user_perm), kwargs, name
    )

def re_path(regex, view, kwargs=None, name=None, perm=None, user_perm=None):
    return dj_re_path(
        regex, login_permission_decorator(view, re_path, perm, user_perm), kwargs, name
    )


def user_view_permission(user, path=None, name=None, args=None, kwargs=None):
    """
    If desired url was created with url / path / re_path functions above,
    check if given user has acces to it
    """
    if kwargs is None:
        kwargs = {}
    if not (name or path):
        raise Exception("Either view name or path must be given")
    if name:
        path = reverse(name, args=args, kwargs=kwargs)
    view_func = resolve(path).func

    if getattr(view_func, "login_required", False):
        if not user.is_authenticated:
            return False

    permissions = getattr(view_func, "permissions", None)
    if permissions and len(permissions) == 1 and permissions[0] is None:
        permissions = None
    if permissions:
        return user.has_perms(view_func.permissions)
    elif hasattr(view_func, "user_permission") and view_func.user_permission:
        return view_func.user_permission(user)
    else:
        return True


def decorate_subpatterns(patterns, path_fc, perm=None, user_perm=None):
    res = []
    for pattern in patterns:
        if isinstance(pattern, URLPattern):

            re_pattern = None

            if hasattr(pattern, "_regex"):
                re_pattern = pattern._regex
            elif hasattr(pattern, "pattern"):
                in_pattern = pattern.pattern
                if hasattr(in_pattern, "_route"):
                    re_pattern = in_pattern._route
                    path_fc = path
                else:
                    path_fc = re_path
                    re_pattern = in_pattern.regex.pattern

            pattern = path_fc(
                re_pattern, pattern.callback, pattern.default_args, pattern.name, perm, user_perm
            )

            res.append(pattern)
        elif isinstance(pattern, URLResolver):

            pattern = URLResolver(
                pattern.pattern,
                decorate_subpatterns(pattern.url_patterns, path_fc, perm, user_perm),
                pattern.default_kwargs,
                pattern.app_name,
                pattern.namespace
            )
            # pattern.url_patterns = decorate_subpatterns(pattern.url_patterns, perm)
            res.append(pattern)
        else:
            res.append(pattern)

    return res


def login_permission_decorator(
    function=None, path_fc=None, perm=None, user_perm=None, login_url=None
):
    """This decorator first check if you are logged in. If not it redirect you to login page.
    Secondly it check you for permissions and raises error if that check fails
    """
    if not isinstance(perm, (list, tuple)):
        perms = (perm, )
    else:
        perms = perm

    def check(user):
        if user.is_authenticated:
            if perms[0] is None and user_perm is None:
                return True
            elif user_perm and user_perm(get_current_request()):
                return True
            elif perms[0] is not None and user.has_perms(perms):
                return True
            else:
                raise PermissionDenied("You don't have permission to access this page.")
        else:
            return False

    actual_decorator = user_passes_test(check, login_url=login_url)
    if isinstance(function, tuple):
        # if perm:
        a, b, c = function
        if isinstance(a, ModuleType):
            a = a.urlpatterns
        a = decorate_subpatterns(a, path_fc, perms, user_perm)
        function = (a, b, c)

        return function
        # ret = PermTuple(function)
        # ret = function
    elif function:
        ret = actual_decorator(function)
    else:
        ret = actual_decorator

    # merge current perms and new perms, remove None if something else is set
    current_perms = getattr(ret, "permissions", (None, ))
    if current_perms != (None, ):
        if perms != (None, ):
            cpl = set(current_perms)
            if perms:
                cpl.update(set(perms))
            if cpl:
                perms = tuple(cpl)
        else:
            perms = current_perms

    ret.permissions = perms

    cup = getattr(ret, "user_permission", None)
    if cup is None:
        ret.user_permission = user_perm
    ret.login_required = True
    return ret
