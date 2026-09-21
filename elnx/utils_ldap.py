from django_python3_ldap.utils import format_search_filters  # pyrefly: ignore (temorary)


def custom_format_search_filters(ldap_fields):
    # Add in simple filters.
    ldap_fields["memberOf"] = "***REMOVED***,cn=groups,cn=accounts,dc=img,dc=local"
    # # Call the base format callable.
    search_filters = format_search_filters(ldap_fields)
    # # Advanced: apply custom LDAP filter logic.
    # search_filters.append("(|(memberOf=groupA)(memberOf=GroupB))")
    # # All done!
    return search_filters


def no_filters(ldap_fields):
    # Add in simple filters.
    # # Call the base format callable.
    search_filters = format_search_filters(ldap_fields)
    # # Advanced: apply custom LDAP filter logic.
    # search_filters.append("(|(memberOf=groupA)(memberOf=GroupB))")
    # # All done!
    return search_filters
