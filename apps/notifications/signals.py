from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from apps.bookings.models import Booking
from apps.payments.models import Payment
from apps.reviews.models import Review
from .models import Notification

@receiver(post_save, sender=Booking)
def create_booking_notifications(sender, instance, created, **kwargs):
    """Create notifications for booking events"""
    if created:
        # Notify customer about booking creation
        Notification.create_notification(
            recipient=instance.customer,
            title="Booking Created Successfully",
            message=f"Your booking for {instance.service.name} has been created and is pending approval.",
            notification_type='booking_created',
            priority='medium',
            booking=instance
        )
        
        # Notify admin about new booking (get admin users)
        from apps.accounts.models import Role
        admin_role = Role.objects.filter(name='admin').first()
        if admin_role:
            admin_users = admin_role.user_set.filter(is_active=True)
            for admin in admin_users:
                Notification.create_notification(
                    recipient=admin,
                    title="New Booking Received",
                    message=f"New booking #{instance.id} from {instance.customer.get_full_name()} requires approval.",
                    notification_type='booking_created',
                    priority='high',
                    booking=instance
                )

@receiver(pre_save, sender=Booking)
def booking_status_change_notifications(sender, instance, **kwargs):
    """Create notifications when booking status changes"""
    if instance.pk:  # Only for existing bookings
        try:
            old_instance = Booking.objects.get(pk=instance.pk)
            
            # Status changed
            if old_instance.status != instance.status:
                if instance.status == 'confirmed':
                    Notification.create_notification(
                        recipient=instance.customer,
                        title="Booking Confirmed",
                        message=f"Your booking for {instance.service.name} has been confirmed!",
                        notification_type='booking_confirmed',
                        priority='high',
                        booking=instance
                    )
                
                elif instance.status == 'completed':
                    Notification.create_notification(
                        recipient=instance.customer,
                        title="Service Completed",
                        message=f"Your {instance.service.name} service has been completed. Please leave a review!",
                        notification_type='booking_completed',
                        priority='medium',
                        booking=instance
                    )
                
                elif instance.status == 'cancelled':
                    Notification.create_notification(
                        recipient=instance.customer,
                        title="Booking Cancelled",
                        message=f"Your booking for {instance.service.name} has been cancelled.",
                        notification_type='booking_cancelled',
                        priority='high',
                        booking=instance
                    )
            
            # Worker assigned
            if old_instance.worker != instance.worker and instance.worker:
                # Notify customer about worker assignment
                Notification.create_notification(
                    recipient=instance.customer,
                    title="Worker Assigned",
                    message=f"{instance.worker.get_full_name()} has been assigned to your booking.",
                    notification_type='booking_assigned',
                    priority='medium',
                    booking=instance
                )
                
                # Notify worker about new assignment
                Notification.create_notification(
                    recipient=instance.worker,
                    title="New Job Assignment",
                    message=f"You have been assigned to a new cleaning job for {instance.customer.get_full_name()}.",
                    notification_type='booking_assigned',
                    priority='high',
                    booking=instance
                )
        
        except Booking.DoesNotExist:
            pass

@receiver(post_save, sender=Payment)
def create_payment_notifications(sender, instance, created, **kwargs):
    """Create notifications for payment events"""
    if created:
        if instance.status == 'completed':
            # Notify customer about successful payment
            Notification.create_notification(
                recipient=instance.customer,
                title="Payment Successful",
                message=f"Your advance payment of ₹{instance.amount} has been processed successfully.",
                notification_type='payment_received',
                priority='medium',
                booking=instance.booking,
                payment=instance
            )
            
            # Notify worker about payment received (if assigned)
            if instance.booking and instance.booking.worker:
                Notification.create_notification(
                    recipient=instance.booking.worker,
                    title="Payment Received for Your Job",
                    message=f"A payment of ₹{instance.amount} has been received for your job (Booking #{instance.booking.id}).",
                    notification_type='payment_received',
                    priority='medium',
                    booking=instance.booking,
                    payment=instance
                )
            
            # Notify admin about payment received
            from apps.accounts.models import Role
            admin_role = Role.objects.filter(name='admin').first()
            if admin_role:
                admin_users = admin_role.user_set.filter(is_active=True)
                for admin in admin_users:
                    Notification.create_notification(
                        recipient=admin,
                        title="Payment Received",
                        message=f"Payment of ₹{instance.amount} received for booking #{instance.booking.id}.",
                        notification_type='payment_received',
                        priority='low',
                        booking=instance.booking,
                        payment=instance
                    )
        
        elif instance.status == 'failed':
            # Notify customer about failed payment
            Notification.create_notification(
                recipient=instance.customer,
                title="Payment Failed",
                message=f"Your payment of ₹{instance.amount} could not be processed. Please try again.",
                notification_type='payment_failed',
                priority='high',
                booking=instance.booking,
                payment=instance
            )

@receiver(post_save, sender=Review)
def create_review_notifications(sender, instance, created, **kwargs):
    """Create notifications for review events"""
    if created:
        # Notify worker about new review
        Notification.create_notification(
            recipient=instance.worker,
            title="New Review Received",
            message=f"You received a {instance.rating}-star review from {instance.customer.get_full_name()}.",
            notification_type='review_received',
            priority='medium',
            booking=instance.booking
        )