# Generated manually to fix payment fields safely
from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0001_initial'),
    ]

    operations = [
        # Use proper Django field operations instead of raw SQL
        migrations.AddField(
            model_name='payment',
            name='upi_id',
            field=models.CharField(max_length=100, blank=True, null=True),
        ),
        
        migrations.AlterField(
            model_name='payment',
            name='card_holder_name',
            field=models.CharField(max_length=100, blank=True, null=True),
        ),
        
        migrations.AlterField(
            model_name='payment',
            name='card_last_four',
            field=models.CharField(max_length=4, blank=True, null=True),
        ),
    ]