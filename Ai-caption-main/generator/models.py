from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import secrets


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Workspace(TimestampedModel):
    name = models.CharField(max_length=120)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_workspaces")
    members = models.ManyToManyField(User, through="WorkspaceMembership", related_name="caption_workspaces")

    def __str__(self):
        return self.name


class WorkspaceMembership(TimestampedModel):
    ROLE_OWNER = "owner"
    ROLE_ADMIN = "admin"
    ROLE_MEMBER = "member"

    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_ADMIN, "Admin"),
        (ROLE_MEMBER, "Member"),
    ]

    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="workspace_memberships")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)

    class Meta:
        unique_together = ("workspace", "user")

    def __str__(self):
        return f"{self.workspace} - {self.user} - {self.role}"


class UserProfile(TimestampedModel):
    PLAN_FREE = "free"
    PLAN_WEEKLY = "weekly"
    PLAN_MONTHLY = "monthly"

    PLAN_CHOICES = [
        (PLAN_FREE, "Free"),
        (PLAN_WEEKLY, "Weekly"),
        (PLAN_MONTHLY, "Monthly"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="caption_profile")
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default=PLAN_FREE)
    free_generations_used = models.PositiveIntegerField(default=0)
    premium_until = models.DateTimeField(blank=True, null=True)
    email_verified = models.BooleanField(default=False)
    google_sub = models.CharField(max_length=128, blank=True)
    referral_code = models.CharField(max_length=20, unique=True, blank=True, null=True)
    referred_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="caption_referrals")

    def is_premium_active(self):
        return bool(self.premium_until and self.premium_until > timezone.now())

    def can_generate(self):
     if self.plan == self.PLAN_MONTHLY and self.is_premium_active():
        return True  # unlimited
     if self.plan == self.PLAN_WEEKLY and self.is_premium_active():
        return self.free_generations_used < 20
     return self.free_generations_used < 5  # free plan

    def remaining_free_generations(self):
        if self.plan == self.PLAN_MONTHLY and self.is_premium_active():
            return 99999  # unlimited
        if self.plan == self.PLAN_WEEKLY and self.is_premium_active():
            return max(0, 20 - self.free_generations_used)
        return max(0, 5 - self.free_generations_used)

    def __str__(self):
        return f"{self.user.username} - {self.plan}"

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = secrets.token_urlsafe(7).replace("-", "").replace("_", "")[:10]
        super().save(*args, **kwargs)


class Payment(TimestampedModel):
    STATUS_CREATED = "created"
    STATUS_PAID = "paid"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_CREATED, "Created"),
        (STATUS_PAID, "Paid"),
        (STATUS_FAILED, "Failed"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="caption_payments")
    plan = models.CharField(max_length=20)
    amount = models.PositiveIntegerField()
    currency = models.CharField(max_length=10, default="INR")
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_CREATED)

    def __str__(self):
        return f"{self.user.username} - {self.plan} - {self.status}"


class GeneratedCaption(TimestampedModel):
    TONE_CHOICES = [
        ("professional", "Professional"),
        ("friendly", "Friendly"),
        ("luxury", "Luxury"),
        ("funny", "Funny"),
        ("bold", "Bold"),
        ("minimal", "Minimal"),
    ]
    LENGTH_CHOICES = [("short", "Short"), ("medium", "Medium"), ("long", "Long")]
    PLATFORM_CHOICES = [
        ("instagram", "Instagram"),
        ("linkedin", "LinkedIn"),
        ("twitter", "X/Twitter"),
        ("facebook", "Facebook"),
        ("youtube", "YouTube"),
        ("tiktok", "TikTok"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="generated_captions", blank=True, null=True)
    workspace = models.ForeignKey(Workspace, on_delete=models.SET_NULL, related_name="captions", blank=True, null=True)
    media = models.FileField(upload_to="uploads/")
    raw_caption = models.TextField()
    final_caption = models.TextField()
    hashtags = models.TextField()
    tone = models.CharField(max_length=30, choices=TONE_CHOICES, default="friendly")
    length = models.CharField(max_length=20, choices=LENGTH_CHOICES, default="medium")
    platform = models.CharField(max_length=30, choices=PLATFORM_CHOICES, default="instagram")
    language = models.CharField(max_length=40, default="English")
    emoji_level = models.PositiveSmallIntegerField(default=2)
    prompt = models.TextField(blank=True)
    ai_model = models.CharField(max_length=50, blank=True, null=True)


    def __str__(self):
        return self.final_caption[:50]


    def delete(self, *args, **kwargs):
        self.media.delete()
        super().delete(*args, **kwargs)


class RefreshToken(TimestampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="caption_refresh_tokens")
    token_hash = models.CharField(max_length=128, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(blank=True, null=True)
    user_agent = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)

    def is_active(self):
        return not self.revoked_at and self.expires_at > timezone.now()


class EmailToken(TimestampedModel):
    PURPOSE_VERIFY = "verify_email"
    PURPOSE_PASSWORD_RESET = "password_reset"
    PURPOSE_CHOICES = [(PURPOSE_VERIFY, "Verify email"), (PURPOSE_PASSWORD_RESET, "Password reset")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="caption_email_tokens")
    purpose = models.CharField(max_length=30, choices=PURPOSE_CHOICES)
    token_hash = models.CharField(max_length=128, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(blank=True, null=True)

    def is_active(self):
        return not self.used_at and self.expires_at > timezone.now()


class ActivityLog(TimestampedModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, related_name="caption_activity", blank=True, null=True)
    action = models.CharField(max_length=80, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)

    def __str__(self):
        return self.action


class ApiKey(TimestampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="caption_api_keys")
    name = models.CharField(max_length=80)
    key_prefix = models.CharField(max_length=16, db_index=True)
    key_hash = models.CharField(max_length=128, unique=True)
    last_used_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)

    def is_active(self):
        return not self.revoked_at

    def __str__(self):
        return f"{self.user} - {self.name}"


class PublicApiUsage(TimestampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="caption_api_usage")
    endpoint = models.CharField(max_length=120)
    status_code = models.PositiveSmallIntegerField(default=200)


class Notification(TimestampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="caption_notifications")
    subject = models.CharField(max_length=160)
    body = models.TextField()
    sent_at = models.DateTimeField(blank=True, null=True)
