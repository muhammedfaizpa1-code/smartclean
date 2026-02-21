# Generated manually to fix all nullable payment fields
from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0004_fix_nullable_card_fields'),
    ]

    operations = [
        # Make all optional payment fields properly nullable
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN card_last_four VARCHAR(4) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN card_last_four VARCHAR(4) NOT NULL;"
        ),
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN card_holder_name VARCHAR(100) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN card_holder_name VARCHAR(100) NOT NULL;"
        ),
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN upi_id VARCHAR(100) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN upi_id VARCHAR(100) NOT NULL;"
        ),
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN razorpay_order_id VARCHAR(100) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN razorpay_order_id VARCHAR(100) NOT NULL;"
        ),
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN razorpay_payment_id VARCHAR(100) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN razorpay_payment_id VARCHAR(100) NOT NULL;"
        ),
        migrations.RunSQL(
            "ALTER TABLE payments_payment MODIFY COLUMN razorpay_signature VARCHAR(200) NULL;",
            reverse_sql="ALTER TABLE payments_payment MODIFY COLUMN razorpay_signature VARCHAR(200) NOT NULL;"
        ),
    ]