from pathlib import Path

from django.core.management.base import BaseCommand

from assistant.models import HelpArticle


class Command(BaseCommand):
    help = "Load help articles from Markdown files. The first line is the title."

    def add_arguments(self, parser):
        # Let readers pass another folder. Use knowledge by default.
        parser.add_argument("folder", nargs="?", default="knowledge")

    def handle(self, *args, folder, **options):
        for path in sorted(Path(folder).glob("*.md")):
            # Split the Markdown heading and article body at the first newline.
            title, _, body = path.read_text(encoding="utf-8").partition("\n")
            # Match articles by title so a second import updates the same records.
            article, created = HelpArticle.objects.update_or_create(
                title=title.lstrip("# ").strip(),
                defaults={"body": body.strip()},
            )
            action = "Added" if created else "Updated"
            self.stdout.write(f"{action}: {article.title}")
