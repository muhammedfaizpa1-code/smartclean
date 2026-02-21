# Generated manually to optimize payment model
from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0005_fix_all_nullable_fields'),
    ]

    operations = [
        # Remove unnecessary fields to optimize the payment table
        migrations.RemoveField(
            model_name='payment',
            name='razorpay_order_id',
        ),
        migrations.RemoveField(
            model_name='payment',
            name='razorpay_signature',
        ),
        migrations.RemoveField(
            model_name='payment',
            name='card_holder_name',
        ),
        migrations.RemoveField(
            model_name='payment',
            name='upi_id',
        ),
        
        # Simplify status choices
        migrations.AlterField(
            model_name='payment',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('completed', 'Completed'),
                    ('failed', 'Failed')
                ],
                default='pending',
                max_length=20
            ),
        ),
    ]