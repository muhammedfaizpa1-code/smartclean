// SmartClean JavaScript Functions

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Profile picture preview functionality
    const profileInput = document.getElementById('id_profile_image');
    const profilePreview = document.getElementById('profilePreview');
    
    if (profileInput && profilePreview) {
        profileInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                // Validate file type
                if (!file.type.startsWith('image/')) {
                    alert('Please select a valid image file.');
                    this.value = '';
                    return;
                }
                
                // Validate file size (max 5MB)
                if (file.size > 5 * 1024 * 1024) {
                    alert('Please select an image smaller than 5MB.');
                    this.value = '';
                    return;
                }
                
                const reader = new FileReader();
                reader.onload = function(e) {
                    profilePreview.innerHTML = `
                        <img src="${e.target.result}" alt="Profile Preview">
                        <div class="profile-picture-overlay">
                            <i class="fas fa-camera"></i>
                        </div>
                    `;
                };
                reader.readAsDataURL(file);
            }
        });
        
        // Allow clicking on preview to trigger file input
        profilePreview.addEventListener('click', function() {
            profileInput.click();
        });
    }

    // Price calculation for booking form
    const bookingForm = document.getElementById('booking-form');
    if (bookingForm) {
        const roomsInput = document.getElementById('id_number_of_rooms');
        const areaInput = document.getElementById('id_house_area');
        const cleaningTypeSelect = document.getElementById('id_cleaning_type');
        const rushCheckbox = document.getElementById('id_is_rush');
        const additionalServices = document.querySelectorAll('input[name="additional_services"]');
        const priceDisplay = document.getElementById('price-display');

        function calculatePrice() {
            const rooms = parseInt(roomsInput.value) || 0;
            const area = parseFloat(areaInput.value) || 0;
            const cleaningType = cleaningTypeSelect.value;
            const isRush = rushCheckbox ? rushCheckbox.checked : false;
            const selectedServices = Array.from(additionalServices)
                .filter(cb => cb.checked)
                .map(cb => cb.value);

            if (rooms > 0 && area > 0) {
                const formData = new FormData();
                formData.append('rooms', rooms);
                formData.append('area', area);
                formData.append('cleaning_type', cleaningType);
                if (isRush) formData.append('is_rush', isRush);
                selectedServices.forEach(service => {
                    formData.append('additional_services', service);
                });
                formData.append('csrfmiddlewaretoken', document.querySelector('[name=csrfmiddlewaretoken]').value);

                fetch('/bookings/calculate-price/', {
                    method: 'POST',
                    body: formData
                })
                .then(response => response.json())
                .then(data => {
                    if (data.error) {
                        console.error('Price calculation error:', data.error);
                    } else {
                        updatePriceDisplay(data);
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                });
            }
        }

        function updatePriceDisplay(priceData) {
            if (priceDisplay) {
                priceDisplay.innerHTML = `
                    <div class="price-breakdown">
                        <div class="price-item">
                            <span>Base Price:</span>
                            <span>${priceData.base_price.toFixed(2)}</span>
                        </div>
                        ${priceData.additional_price > 0 ? `
                        <div class="price-item">
                            <span>Additional Services:</span>
                            <span>${priceData.additional_price.toFixed(2)}</span>
                        </div>
                        ` : ''}
                        ${priceData.rush_charge > 0 ? `
                        <div class="price-item">
                            <span>Rush Charge:</span>
                            <span>${priceData.rush_charge.toFixed(2)}</span>
                        </div>
                        ` : ''}
                        <div class="price-item price-total">
                            <span>Total:</span>
                            <span class="price">${priceData.total_price.toFixed(2)}</span>
                        </div>
                    </div>
                `;
            }
        }

        // Add event listeners for price calculation
        if (roomsInput) roomsInput.addEventListener('input', calculatePrice);
        if (areaInput) areaInput.addEventListener('input', calculatePrice);
        if (cleaningTypeSelect) cleaningTypeSelect.addEventListener('change', calculatePrice);
        if (rushCheckbox) rushCheckbox.addEventListener('change', calculatePrice);
        additionalServices.forEach(cb => {
            cb.addEventListener('change', calculatePrice);
        });
    }

    // Enhanced form validation and submission handling
    const forms = document.querySelectorAll('.needs-validation');
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            // Prevent double submission
            const submitButton = form.querySelector('button[type="submit"]');
            if (submitButton && submitButton.disabled) {
                event.preventDefault();
                return false;
            }

            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                
                // Focus on first invalid field
                const firstInvalid = form.querySelector(':invalid');
                if (firstInvalid) {
                    firstInvalid.focus();
                    firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            } else {
                // Show loading state
                if (submitButton) {
                    const originalText = submitButton.innerHTML;
                    submitButton.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Processing...';
                    submitButton.disabled = true;
                    
                    // Store original text for potential restoration
                    submitButton.setAttribute('data-original-text', originalText);
                    
                    // Re-enable after timeout as fallback
                    setTimeout(() => {
                        if (submitButton.disabled) {
                            submitButton.disabled = false;
                            submitButton.innerHTML = originalText;
                        }
                    }, 10000);
                }
            }
            form.classList.add('was-validated');
        });
        
        // Real-time validation
        const inputs = form.querySelectorAll('input, select, textarea');
        inputs.forEach(input => {
            input.addEventListener('blur', function() {
                if (this.checkValidity()) {
                    this.classList.remove('is-invalid');
                    this.classList.add('is-valid');
                } else {
                    this.classList.remove('is-valid');
                    this.classList.add('is-invalid');
                }
            });
        });
    });

    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => {
                alert.remove();
            }, 300);
        }, 5000);
    });

    // Dashboard stats animation
    const statNumbers = document.querySelectorAll('.stat-number');
    statNumbers.forEach(stat => {
        const finalValue = parseInt(stat.textContent);
        if (!isNaN(finalValue)) {
            let currentValue = 0;
            const increment = finalValue / 50;
            const timer = setInterval(() => {
                currentValue += increment;
                if (currentValue >= finalValue) {
                    stat.textContent = finalValue;
                    clearInterval(timer);
                } else {
                    stat.textContent = Math.floor(currentValue);
                }
            }, 30);
        }
    });

    // Search functionality
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const searchableItems = document.querySelectorAll('.searchable-item');
            
            searchableItems.forEach(item => {
                const text = item.textContent.toLowerCase();
                if (text.includes(searchTerm)) {
                    item.style.display = '';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    }

    // Date picker enhancement
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(input => {
        // Set minimum date to today
        const today = new Date().toISOString().split('T')[0];
        input.setAttribute('min', today);
    });

    // Time picker enhancement
    const timeInputs = document.querySelectorAll('input[type="time"]');
    timeInputs.forEach(input => {
        input.addEventListener('change', function() {
            const selectedTime = this.value;
            const [hours, minutes] = selectedTime.split(':');
            const hour = parseInt(hours);
            
            // Business hours validation (8 AM to 6 PM)
            if (hour < 8 || hour > 18) {
                alert('Please select a time between 8:00 AM and 6:00 PM');
                this.value = '09:00';
            }
        });
    });

    // Rating stars interaction
    const ratingStars = document.querySelectorAll('.rating-star');
    ratingStars.forEach((star, index) => {
        star.addEventListener('click', function() {
            const rating = index + 1;
            const ratingInput = document.getElementById('id_rating');
            if (ratingInput) {
                ratingInput.value = rating;
            }
            
            // Update visual stars
            ratingStars.forEach((s, i) => {
                if (i < rating) {
                    s.classList.add('active');
                } else {
                    s.classList.remove('active');
                }
            });
        });
        
        star.addEventListener('mouseover', function() {
            const rating = index + 1;
            ratingStars.forEach((s, i) => {
                if (i < rating) {
                    s.classList.add('hover');
                } else {
                    s.classList.remove('hover');
                }
            });
        });
    });

    // Payment method toggle
    const paymentMethodSelect = document.getElementById('id_payment_method');
    if (paymentMethodSelect) {
        paymentMethodSelect.addEventListener('change', function() {
            const cardFields = document.getElementById('card-fields');
            const upiFields = document.getElementById('upi-fields');
            
            if (cardFields) cardFields.style.display = 'none';
            if (upiFields) upiFields.style.display = 'none';
            
            if (this.value === 'card' && cardFields) {
                cardFields.style.display = 'block';
            } else if (this.value === 'upi' && upiFields) {
                upiFields.style.display = 'block';
            }
        });
    }

    // Confirmation dialogs
    const deleteButtons = document.querySelectorAll('.btn-delete');
    deleteButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to delete this item?')) {
                e.preventDefault();
            }
        });
    });

    // Password strength indicator
    const passwordInputs = document.querySelectorAll('input[type="password"]');
    passwordInputs.forEach(input => {
        if (input.id === 'id_password1') {
            input.addEventListener('input', function() {
                const password = this.value;
                const strength = calculatePasswordStrength(password);
                showPasswordStrength(this, strength);
            });
        }
    });

    function calculatePasswordStrength(password) {
        let score = 0;
        if (password.length >= 8) score++;
        if (/[a-z]/.test(password)) score++;
        if (/[A-Z]/.test(password)) score++;
        if (/[0-9]/.test(password)) score++;
        if (/[^A-Za-z0-9]/.test(password)) score++;
        return score;
    }

    function showPasswordStrength(input, strength) {
        let strengthIndicator = input.parentNode.querySelector('.password-strength');
        if (!strengthIndicator) {
            strengthIndicator = document.createElement('div');
            strengthIndicator.className = 'password-strength mt-1';
            input.parentNode.appendChild(strengthIndicator);
        }

        const strengthLevels = ['Very Weak', 'Weak', 'Fair', 'Good', 'Strong'];
        const strengthColors = ['#dc3545', '#fd7e14', '#ffc107', '#20c997', '#28a745'];
        
        if (strength > 0) {
            strengthIndicator.innerHTML = `
                <div class="progress" style="height: 5px;">
                    <div class="progress-bar" style="width: ${strength * 20}%; background-color: ${strengthColors[strength - 1]}"></div>
                </div>
                <small style="color: ${strengthColors[strength - 1]}">${strengthLevels[strength - 1]}</small>
            `;
        } else {
            strengthIndicator.innerHTML = '';
        }
    }
});

// Utility functions
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.top = '20px';
    notification.style.right = '20px';
    notification.style.zIndex = '9999';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

function formatTime(timeString) {
    const time = new Date(`2000-01-01T${timeString}`);
    return time.toLocaleTimeString('en-US', {
        hour: 'numeric',
        minute: '2-digit',
        hour12: true
    });
}