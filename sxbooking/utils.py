def permissions(user):
    return {
        "book": True,
        "approve": False,
        "administrate": user.is_superuser,
        "modify_others": user.is_superuser,
        "change_user": user.is_superuser,
        "user_id": user.pk,
    }
