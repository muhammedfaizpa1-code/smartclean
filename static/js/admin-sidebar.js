// Admin Sidebar JavaScript with Complete Modal Fixes
document.addEventListener('DOMContentLoaded', function() {
    const sidebar = document.getElementById('sidebar');
    const sidebarToggleTop = document.getElementById('sidebarToggleTop');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarToggleDesktop = document.getElementById('sidebarToggleDesktop');
    const mainContent = document.querySelector('.main-content');
    
    // Create overlay for mobile
    const overlay = document.createElement('div');
    overlay.className = 'sidebar-overlay';
    document.body.appendChild(overlay);
    
    // Modal management - CRITICAL FIX
    let activeModals = new Set();
    let originalBodyStyle = {
        overflow: '',
        paddingRight: ''
    };
    
    // Store original body styles
    originalBodyStyle.overflow = document.body.style.overflow;
    originalBodyStyle.paddingRight = document.body.style.paddingRight;
    
    // Toggle sidebar function for mobile
    function toggleSidebar() {
        if (window.innerWidth <= 991.98) {
            sidebar.classList.toggle('show');
            overlay.classList.toggle('show');
            document.body.classList.toggle('sidebar-open');
        }
    }
    
    // Toggle sidebar collapse/expand for desktop
    function toggleSidebarCollapse() {
        if (window.innerWidth > 991.98) {
            sidebar.classList.toggle('collapsed');
            
            // Update the toggle button icon
            updateToggleIcon();
            
            // Save state to localStorage
            const isCollapsed = sidebar.classList.contains('collapsed');
            localStorage.setItem('adminSidebarCollapsed', isCollapsed);
        }
    }
    
    // Update toggle button icon based on sidebar state
    function updateToggleIcon() {
        const toggleButton = document.getElementById('sidebarToggleDesktop');
        if (!toggleButton) return;
        
        const angleIcon = toggleButton.querySelector('.fa-angle-left, .fa-angle-right');
        if (!angleIcon) return;
        
        if (sidebar.classList.contains('collapsed')) {
            // When collapsed, show right angle
            angleIcon.className = 'fa-solid fa-angle-right';
        } else {
            // When expanded, show left angle
            angleIcon.className = 'fa-solid fa-angle-left';
        }
    }
    
    // Close sidebar function
    function closeSidebar() {
        sidebar.classList.remove('show');
        overlay.classList.remove('show');
        document.body.classList.remove('sidebar-open');
    }
    
    // CRITICAL MODAL FIXES
    function cleanupModalBackdrops() {
        const backdrops = document.querySelectorAll('.modal-backdrop');
        const openModals = document.querySelectorAll('.modal.show');
        
        // Remove excess backdrops
        if (backdrops.length > openModals.length) {
            for (let i = openModals.length; i < backdrops.length; i++) {
                backdrops[i].remove();
            }
        }
        
        // If no modals are open, clean everything
        if (openModals.length === 0) {
            backdrops.forEach(backdrop => backdrop.remove());
            document.body.classList.remove('modal-open');
            document.body.style.overflow = originalBodyStyle.overflow;
            document.body.style.paddingRight = originalBodyStyle.paddingRight;
            activeModals.clear();
        }
    }
    
    function handleModalShow(event) {
        const modal = event.target;
        const modalId = modal.id;
        
        // Add to active modals
        activeModals.add(modalId);
        
        // Clean up any orphaned backdrops first
        setTimeout(() => {
            cleanupModalBackdrops();
        }, 50);
        
        // Ensure proper z-index
        modal.style.zIndex = 1055;
        
        // Fix backdrop z-index
        setTimeout(() => {
            const backdrop = document.querySelector('.modal-backdrop');
            if (backdrop) {
                backdrop.style.zIndex = 1050;
            }
        }, 100);
    }
    
    function handleModalHide(event) {
        const modal = event.target;
        const modalId = modal.id;
        
        // Remove from active modals
        activeModals.delete(modalId);
        
        // Clean up after a delay
        setTimeout(() => {
            cleanupModalBackdrops();
        }, 150);
    }
    
    function handleModalHidden(event) {
        const modal = event.target;
        
        // Reset modal styles
        modal.style.zIndex = '';
        
        // Final cleanup
        setTimeout(() => {
            cleanupModalBackdrops();
        }, 200);
    }
    
    // Event listeners
    if (sidebarToggleTop) {
        sidebarToggleTop.addEventListener('click', toggleSidebar);
    }
    
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', closeSidebar);
    }
    
    if (sidebarToggleDesktop) {
        sidebarToggleDesktop.addEventListener('click', toggleSidebarCollapse);
    }
    
    // Close sidebar when clicking overlay
    overlay.addEventListener('click', closeSidebar);
    
    // CRITICAL: Modal event listeners
    document.addEventListener('show.bs.modal', handleModalShow);
    document.addEventListener('hide.bs.modal', handleModalHide);
    document.addEventListener('hidden.bs.modal', handleModalHidden);
    
    // Emergency cleanup on any click
    document.addEventListener('click', function(e) {
        // If clicking outside modal and no modals should be open
        if (!e.target.closest('.modal') && !e.target.closest('[data-bs-toggle="modal"]')) {
            setTimeout(() => {
                const openModals = document.querySelectorAll('.modal.show');
                if (openModals.length === 0) {
                    cleanupModalBackdrops();
                }
            }, 100);
        }
    });
    
    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', function(e) {
        if (window.innerWidth <= 991.98) {
            if (!sidebar.contains(e.target) && 
                !sidebarToggleTop.contains(e.target) && 
                sidebar.classList.contains('show')) {
                closeSidebar();
            }
        }
    });
    
    // Handle window resize
    window.addEventListener('resize', function() {
        if (window.innerWidth > 991.98) {
            closeSidebar();
            // Restore collapsed state on desktop
            const isCollapsed = localStorage.getItem('adminSidebarCollapsed') === 'true';
            if (isCollapsed) {
                sidebar.classList.add('collapsed');
            }
            updateToggleIcon();
        } else {
            // Remove collapsed state on mobile
            sidebar.classList.remove('collapsed');
        }
    });
    
    // Restore sidebar state on page load
    if (window.innerWidth > 991.98) {
        const isCollapsed = localStorage.getItem('adminSidebarCollapsed') === 'true';
        if (isCollapsed) {
            sidebar.classList.add('collapsed');
        }
        updateToggleIcon();
    }
    
    // Smooth scrolling for sidebar navigation
    const sidebarLinks = document.querySelectorAll('.sidebar-nav .nav-link');
    sidebarLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            // Add loading state
            const icon = this.querySelector('i');
            if (icon) {
                const originalIcon = icon.className;
                icon.className = 'fas fa-spinner fa-spin';
                
                // Restore icon after a short delay (for visual feedback)
                setTimeout(() => {
                    icon.className = originalIcon;
                }, 500);
            }
            
            // Close sidebar on mobile after clicking a link
            if (window.innerWidth <= 991.98) {
                setTimeout(closeSidebar, 100);
            }
        });
    });
    
    // Add active state to current page
    const currentPath = window.location.pathname;
    sidebarLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href && (href === currentPath || currentPath.startsWith(href + '/'))) {
            link.classList.add('active');
        }
    });
    
    // Notification count animation
    function animateNotificationBadge(badge) {
        if (badge && badge.style.display !== 'none') {
            badge.style.transform = 'scale(1.2)';
            setTimeout(() => {
                badge.style.transform = 'scale(1)';
            }, 200);
        }
    }
    
    // Update notification counts with animation
    function updateNotificationCount(count) {
        const sidebarBadge = document.getElementById('sidebar-notification-count');
        const topBadge = document.getElementById('top-notification-count');
        
        if (count > 0) {
            if (sidebarBadge) {
                sidebarBadge.textContent = count;
                sidebarBadge.style.display = 'inline';
                animateNotificationBadge(sidebarBadge);
            }
            if (topBadge) {
                topBadge.textContent = count;
                topBadge.style.display = 'inline';
                animateNotificationBadge(topBadge);
            }
        } else {
            if (sidebarBadge) sidebarBadge.style.display = 'none';
            if (topBadge) topBadge.style.display = 'none';
        }
    }
    
    // Expose function globally for notification updates
    window.updateAdminNotificationCount = updateNotificationCount;
    
    // Add keyboard navigation
    document.addEventListener('keydown', function(e) {
        // ESC key closes modals and sidebar
        if (e.key === 'Escape') {
            // Close any open modals first
            const openModals = document.querySelectorAll('.modal.show');
            if (openModals.length > 0) {
                openModals.forEach(modal => {
                    const modalInstance = bootstrap.Modal.getInstance(modal);
                    if (modalInstance) {
                        modalInstance.hide();
                    }
                });
            } else if (window.innerWidth <= 991.98) {
                closeSidebar();
            }
        }
        
        // Alt + A toggles admin sidebar
        if (e.altKey && e.key === 'a') {
            e.preventDefault();
            if (window.innerWidth > 991.98) {
                toggleSidebarCollapse();
            } else {
                toggleSidebar();
            }
        }
    });
    
    // Periodic cleanup to prevent stuck states
    setInterval(() => {
        cleanupModalBackdrops();
    }, 5000);
    
    // Cleanup on page visibility change
    document.addEventListener('visibilitychange', function() {
        if (!document.hidden) {
            setTimeout(cleanupModalBackdrops, 100);
        }
    });
    
    // Removed updateQuickStats and its setInterval to prevent overwriting real stats with mock data.
});

// Utility functions for admin dashboard
window.AdminDashboard = {
    // Show success message
    showSuccess: function(message) {
        this.showAlert(message, 'success');
    },
    
    // Show error message
    showError: function(message) {
        this.showAlert(message, 'danger');
    },
    
    // Show info message
    showInfo: function(message) {
        this.showAlert(message, 'info');
    },
    
    // Show warning message
    showWarning: function(message) {
        this.showAlert(message, 'warning');
    },
    
    // Generic alert function
    showAlert: function(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        alertDiv.style.top = '20px';
        alertDiv.style.right = '20px';
        alertDiv.style.zIndex = '9999';
        alertDiv.style.minWidth = '350px';
        alertDiv.innerHTML = `
            <i class="fas fa-${this.getAlertIcon(type)} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(alertDiv);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    },
    
    // Get appropriate icon for alert type
    getAlertIcon: function(type) {
        const icons = {
            'success': 'check-circle',
            'danger': 'exclamation-triangle',
            'warning': 'exclamation-triangle',
            'info': 'info-circle'
        };
        return icons[type] || 'info-circle';
    },
    
    // Confirm action with user
    confirmAction: function(message, callback) {
        if (confirm(message)) {
            callback();
        }
    },
    
    // Format currency
    formatCurrency: function(amount) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD'
        }).format(amount);
    },
    
    // Format date
    formatDate: function(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
    },
    
    // Export data to CSV
    exportToCSV: function(data, filename) {
        const csv = this.convertToCSV(data);
        const blob = new Blob([csv], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.setAttribute('hidden', '');
        a.setAttribute('href', url);
        a.setAttribute('download', filename);
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    },
    
    // Convert array of objects to CSV
    convertToCSV: function(data) {
        if (!data.length) return '';
        
        const headers = Object.keys(data[0]);
        const csvContent = [
            headers.join(','),
            ...data.map(row => headers.map(header => JSON.stringify(row[header] || '')).join(','))
        ].join('\n');
        
        return csvContent;
    }
};

// CRITICAL: Bootstrap Modal Override to prevent backdrop issues
document.addEventListener('DOMContentLoaded', function() {
    // Store original Bootstrap methods
    const originalShow = bootstrap.Modal.prototype.show;
    const originalHide = bootstrap.Modal.prototype.hide;
    
    // Override show method
    bootstrap.Modal.prototype.show = function() {
        // Clean up any orphaned backdrops before showing
        const orphanedBackdrops = document.querySelectorAll('.modal-backdrop');
        const openModals = document.querySelectorAll('.modal.show');
        
        if (orphanedBackdrops.length > openModals.length) {
            for (let i = openModals.length; i < orphanedBackdrops.length; i++) {
                orphanedBackdrops[i].remove();
            }
        }
        
        // Call original show method
        const result = originalShow.call(this);
        
        // Ensure proper z-index after showing
        setTimeout(() => {
            this._element.style.zIndex = '1055';
            const backdrop = document.querySelector('.modal-backdrop');
            if (backdrop) {
                backdrop.style.zIndex = '1050';
            }
        }, 50);
        
        return result;
    };
    
    // Override hide method
    bootstrap.Modal.prototype.hide = function() {
        const result = originalHide.call(this);
        
        // Clean up after hiding
        setTimeout(() => {
            const remainingBackdrops = document.querySelectorAll('.modal-backdrop');
            const remainingModals = document.querySelectorAll('.modal.show');
            
            // Remove excess backdrops
            if (remainingBackdrops.length > remainingModals.length) {
                for (let i = remainingModals.length; i < remainingBackdrops.length; i++) {
                    remainingBackdrops[i].remove();
                }
            }
            
            // If no modals are open, clean up completely
            if (remainingModals.length === 0) {
                remainingBackdrops.forEach(backdrop => backdrop.remove());
                document.body.classList.remove('modal-open');
                document.body.style.overflow = '';
                document.body.style.paddingRight = '';
            }
        }, 150);
        
        return result;
    };
});