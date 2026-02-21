from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ('bookings', '0004_remove_booking_number_of_bathrooms'),
    ]

    operations = [
        migrations.RunSQL(
            sql="ALTER TABLE bookings_booking DROP COLUMN cleaning_type;",
            reverse_sql="ALTER TABLE bookings_booking ADD COLUMN cleaning_type varchar(20);"
        ),
    ] 