from django.db import models
from django_mongodb_backend.indexes import SearchIndex


# Store one record per chat.
class Conversation(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def agent_session_id(self):
        # Use the conversation's primary key for a stable Agent Engine session ID.
        return f"django-{self.pk}"


# Store each question and reply as a separate record.
class Message(models.Model):
    ROLE_CHOICES = [("user", "You"), ("agent", "Assistant")]

    # Link the message to its chat and delete it if the chat is deleted.
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Display the oldest messages first.
        ordering = ["created_at"]


# Store each policy as a help article with a unique title.
class HelpArticle(models.Model):
    title = models.CharField(max_length=200, unique=True)
    body = models.TextField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "help_articles"
        # Index both fields so a search can match words in the article body.
        indexes = [
            SearchIndex(fields=["title", "body"], name="help_articles_search"),
        ]

    def __str__(self):
        # Show the article's title in the Django admin.
        return self.title
