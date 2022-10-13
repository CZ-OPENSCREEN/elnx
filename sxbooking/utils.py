def permissions(user):
    return {
        "book": user.has_perm("sx_booking.can_create_booking"),
        "request": user.has_perm("sx_booking.can_request_booking"),
        "approve": user.has_perm("sx_booking.can_approve_booking"),
        "administrate": user.has_perm("sx_booking.can_administerate_booking"),
        "modify_others": user.has_perm("sx_booking.can_modify_others_booking"),
        "change_user": user.has_perm("sx_booking.can_change_booking_user"),
        "user_id": user.pk,
    }
