import django_filters
from rest_framework import filters
from screenx import models

class UserFilter(django_filters.rest_framework.FilterSet):
    class Meta:
        model = models.User
        fields = ['is_staff']
