# Generated manually to fix nullable payment fields
from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0002_fix_payment_fields'),
    ]

    operations = [
        # Make card fields nullable for non-card payments
        migrations.AlterField(
            model_name='payment',
            name='card_last_four',
            field=models.CharField(max_length=4, blank=True, null=True),
        ),
        
        migrations.AlterField(
            model_name='payment',
            name='card_holder_name',
            field=models.CharField(max_length=100, blank=True, null=True),
        ),
    ]