from django.contrib import admin

from .models import HelpArticle


@admin.register(HelpArticle)
class HelpArticleAdmin(admin.ModelAdmin):
    # Show when each article changed and let editors search by title or body.
    list_display = ["title", "updated_at"]
    search_fields = ["title", "body"]
