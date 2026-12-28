from django.db import models


class Lead(models.Model):

    # Lead status options
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('qualified', 'Qualified'),
        ('proposal', 'Proposal'),
        ('negotiation', 'Negotiation'),
        ('converted', 'Converted'),
        ('lost', 'Lost'),
    ]

    # Lead source options
    SOURCE_CHOICES = [
        ('website', 'Website'),
        ('referral', 'Referral'),
        ('advertisement', 'Advertisement'),
        ('social_media', 'Social Media'),
        ('walk_in', 'Walk-in'),
        ('other', 'Other'),
    ]

    # Client who owns this lead
    client = models.ForeignKey(
        'roadmap.User',
        on_delete=models.CASCADE,
        related_name='crm_leads'
    )

    # Lead details
    lead_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    mobile = models.CharField(max_length=20)
    company_name = models.CharField(max_length=150, blank=True, null=True)

    # Lead information
    source = models.CharField(
        max_length=30,
        choices=SOURCE_CHOICES,
        default='other'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new'
    )

    description = models.TextField(blank=True, null=True)

    # Employee assigned to this lead
    assigned_to = models.ForeignKey(
        'roadmap.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_crm_leads'
    )

    # User who created this lead
    created_by = models.ForeignKey(
        'roadmap.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_crm_leads'
    )

    # Next follow-up date and time
    next_follow_up = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'crm_leads'
        ordering = ['-created_at']

    def __str__(self):
        return self.lead_name


class LeadFollowUp(models.Model):

    FOLLOW_UP_TYPE_CHOICES = [
        ('contact', 'Contact'),
        ('visit', 'Visit'),
    ]

    lead = models.ForeignKey(
        Lead,
        on_delete=models.CASCADE,
        related_name='follow_ups'
    )

    employee = models.ForeignKey(
        'roadmap.User',
        on_delete=models.CASCADE,
        related_name='crm_follow_ups'
    )

    follow_up_date = models.DateTimeField()

    through = models.CharField(
        max_length=20,
        choices=FOLLOW_UP_TYPE_CHOICES
    )

    description = models.TextField()

    created_by = models.ForeignKey(
        'roadmap.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_crm_follow_ups'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'crm_lead_followups'
        ordering = ['-follow_up_date']

    def __str__(self):
        return f"{self.lead.lead_name} - {self.through}"


class LeadStatusHistory(models.Model):

    lead = models.ForeignKey(
        Lead,
        on_delete=models.CASCADE,
        related_name='status_history'
    )

    previous_status = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    new_status = models.CharField(
        max_length=20,
        choices=Lead.STATUS_CHOICES
    )

    description = models.TextField()

    changed_by = models.ForeignKey(
        'roadmap.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='crm_status_changes'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'crm_lead_status_history'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.lead.lead_name} - {self.new_status}"

