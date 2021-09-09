from screenx.models import User, Timestamps, Attachment, Organization
from rest_framework import serializers
from sxassay.models import Project, Experiment, ExperimentStage, ProjectStatus, ProjectType, FinancingModel, Fund
from sxcm.models import Plate

import os


class ScreenXSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ["id", "_label"]
        read_only_fields = ["_label"]

    _label = serializers.CharField(source='__str__', read_only=True)


class UserSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = User
        fields = ScreenXSerializer.Meta.fields + ['username', 'email', 'fullname', 'first_name', 'last_name',
                  'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
                  'last_login', 'date_joined', 'organizations'
        ]

        read_only_fields = ScreenXSerializer.Meta.read_only_fields + [
            'username', 'email', 'fullname', 'first_name', 'last_name',
            'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
            'last_login', 'date_joined', 'organizations'
        ]


class OrganizationSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = Organization
        fields = ScreenXSerializer.Meta.fields + ['name']


class TimestampSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["created", "modified"]
        read_only_fields = ScreenXSerializer.Meta.read_only_fields + ["created", "modified"]


class ExperimentSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Experiment


class ProjectSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Project
        fields = TimestampSerializer.Meta.fields + ["experiment_set", "supervisors", "screeners"]
    experiment_set = serializers.ListSerializer(child=ExperimentSerializer())
    supervisors = serializers.ListSerializer(child=UserSerializer())
    screeners = serializers.ListSerializer(child=UserSerializer())


class PlateSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Plate




class ProjectTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description", "prefix"]
        model = ProjectType


class ProjectStatusSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description"]
        model = ProjectStatus

class FinancingModelSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description"]
        model = FinancingModel

class AttachmentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["type", "object_id", "objecttype", "filename", "file"]
        read_only_fields = ScreenXSerializer.Meta.read_only_fields + ["filename"]
        model = Attachment

    filename = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return os.path.split(obj.file.name)[1]

class FundSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["type", "object_id", "objecttype", "file"]
        model = Fund


class ExperimentStageSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description"]
        model = ExperimentStage
