
from rest_framework import serializers
from roadmap.models import User
from .models import Lead,LeadFollowUp,LeadStatusHistory

class LeadSerializer(serializers.ModelSerializer):

    assigned_to_name = serializers.CharField(
        source='assigned_to.username',
        read_only=True
    )

    created_by_name = serializers.CharField(
        source='created_by.username',
        read_only=True
    )
    next_follow_up = serializers.DateTimeField(
        required=False,
        allow_null=True
    )

    class Meta:
        model = Lead

        fields = [
            'id',
            'client',
            'lead_name',
            'email',
            'mobile',
            'company_name',
            'source',
            'status',
            'description',
            'assigned_to',
            'assigned_to_name',
            'created_by',
            'created_by_name',
            'next_follow_up',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'client',
            'created_by',
            'created_at',
            'updated_at',
        ]

    def validate_assigned_to(self, value):

         # If no employee is assigned, allow it
        if value is None:
            return None

        request = self.context.get('request')

        if not request:
            return value

        user = request.user

        # Only Client can assign leads to employees
        if user.role_id == 4:
            raise serializers.ValidationError(
                "Employees cannot assign leads to other employees."
            )

        # Assigned employee must belong to the same Client
        if value.role_id != 4:
            raise serializers.ValidationError(
                "Lead can only be assigned to a Client Employee."
            )

        if value.created_by_id != user.id:
            raise serializers.ValidationError(
                "This employee does not belong to your organization."
            )

        return value


class LeadFollowUpSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source='employee.username',
        read_only=True
    )

    created_by_name = serializers.CharField(
        source='created_by.username',
        read_only=True
    )

    class Meta:
        model = LeadFollowUp

        fields = [
            'id',
            'lead',
            'employee',
            'employee_name',
            'follow_up_date',
            'through',
            'description',
            'created_by',
            'created_by_name',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'lead',
            'employee',
            'created_by',
            'created_at',
        ]

class LeadStatusUpdateSerializer(serializers.Serializer):

    status = serializers.ChoiceField(
        choices=Lead.STATUS_CHOICES
    )

    description = serializers.CharField(
        required=True,
        allow_blank=False
    )


class LeadStatusHistorySerializer(serializers.ModelSerializer):

    previous_status_display = serializers.CharField(
        source='get_previous_status_display',
        read_only=True
    )

    new_status_display = serializers.CharField(
        source='get_new_status_display',
        read_only=True
    )

    changed_by_name = serializers.CharField(
        source='changed_by.username',
        read_only=True,
        default=None
    )

    class Meta:
        model = LeadStatusHistory

        fields = [
            'id',
            'lead',
            'previous_status',
            'previous_status_display',
            'new_status',
            'new_status_display',
            'description',
            'changed_by',
            'changed_by_name',
            'created_at'
        ]

        read_only_fields = fields