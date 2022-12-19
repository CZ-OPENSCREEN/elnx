def permissions(user):
    return {
        "book": user.has_perm("sxbooking.create_booking"),
        "request": user.has_perm("sxbooking.request_booking"),
        "approve": user.has_perm("sxbooking.approve_booking"),
        "administrate": user.has_perm("sxbooking.administerate_booking"),
        "modify_others": user.has_perm("sxbooking.modify_others_booking"),
        "change_user": user.has_perm("sxbooking.change_booking_user"),
        "user_id": user.pk,
    }
