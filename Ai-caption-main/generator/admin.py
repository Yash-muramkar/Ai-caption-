from django.contrib import admin

from .models import (
    ActivityLog,
    ApiKey,
    GeneratedCaption,
    Notification,
    Payment,
    PublicApiUsage,
    RefreshToken,
    UserProfile,
    Workspace,
    WorkspaceMembership,
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "email_verified", "free_generations_used", "premium_until", "created_at")
    search_fields = ("user__username", "user__email", "referral_code")
    list_filter = ("plan", "email_verified")


@admin.register(GeneratedCaption)
class GeneratedCaptionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "platform", "tone", "language", "created_at")
    search_fields = ("user__username", "final_caption", "hashtags")
    list_filter = ("platform", "tone", "language")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "amount", "currency", "status", "created_at")
    search_fields = ("user__username", "razorpay_order_id", "razorpay_payment_id")
    list_filter = ("status", "plan")


admin.site.register(Workspace)
admin.site.register(WorkspaceMembership)
admin.site.register(RefreshToken)
admin.site.register(ActivityLog)
admin.site.register(ApiKey)
admin.site.register(PublicApiUsage)
admin.site.register(Notification)
