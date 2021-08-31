from screenx.models import User, Timestamps, Attachment
from rest_framework import serializers
from sxassay.models import Project, Experiment, ExperimentStage, ProjectStatus, ProjectType, FinancingModel, Fund
from sxcm.models import Plate


class ScreenXSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ["id", "_label"]

    _label = serializers.CharField(source='__str__', read_only=True)


class UserSerializer(ScreenXSerializer):
    class Meta:
        model = User

        fields = ScreenXSerializer.Meta.fields + ['username', 'email', 'fullname', 'first_name', 'last_name',
                  'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
                  'last_login', 'date_joined'
                  ]


class TimestampSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["created", "modified"]


class ProjectSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Project


class PlateSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Plate

class ExperimentSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Experiment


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
        fields = ScreenXSerializer.Meta.fields + ["type", "object_id", "objecttype", "file"]
        model = Attachment


class FundSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["type", "object_id", "objecttype", "file"]
        model = Fund
