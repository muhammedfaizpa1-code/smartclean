# Generated manually to fix nullable card fields
from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0003_fix_nullable_fields'),
    ]

    operations = [
        # Ensure card fields are properly nullable
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN card_last_four VARCHAR(4) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN card_last_four VARCHAR(4) NOT NULL;"
        ),
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN card_holder_name VARCHAR(100) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN card_holder_name VARCHAR(100) NOT NULL;"
        ),
    ]