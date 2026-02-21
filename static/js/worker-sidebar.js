// Worker Sidebar JavaScript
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
            localStorage.setItem('sidebarCollapsed', isCollapsed);
        }
    }
    
    // Update toggle button icon based on sidebar state
    function updateToggleIcon() {
        const toggleButton = document.getElementById('sidebarToggleDesktop');
        const angleIcon = toggleButton.querySelector('.fa-angle-left, .fa-angle-right');
        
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
            const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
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
        const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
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
            const originalIcon = icon.className;
            icon.className = 'fas fa-spinner fa-spin';
            
            // Restore icon after a short delay (for visual feedback)
            setTimeout(() => {
                icon.className = originalIcon;
            }, 500);
            
            // Close sidebar on mobile after clicking a link
            if (window.innerWidth <= 991.98) {
                setTimeout(closeSidebar, 100);
            }
        });
    });
    
    // Add active state to current page
    const currentPath = window.location.pathname;
    sidebarLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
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
    window.updateWorkerNotificationCount = updateNotificationCount;
    
    // Add keyboard navigation
    document.addEventListener('keydown', function(e) {
        // ESC key closes sidebar on mobile
        if (e.key === 'Escape' && window.innerWidth <= 991.98) {
            closeSidebar();
        }
        
        // Alt + S toggles sidebar
        if (e.altKey && e.key === 's') {
            e.preventDefault();
            if (window.innerWidth > 991.98) {
                toggleSidebarCollapse();
            } else {
                toggleSidebar();
            }
        }
    });
    
    // Add tooltips for collapsed sidebar (future enhancement)
    if (window.innerWidth > 1200) {
        const navLinks = document.querySelectorAll('.sidebar-nav .nav-link');
        navLinks.forEach(link => {
            const span = link.querySelector('span');
            if (span) {
                const text = span.textContent;
                link.setAttribute('title', text);
                
                // Create tooltip element
                const tooltip = document.createElement('div');
                tooltip.className = 'nav-link-tooltip';
                tooltip.textContent = text;
                link.appendChild(tooltip);
            }
        });
    }
    
    // Smooth page transitions
    const pageContent = document.querySelector('.page-content');
    if (pageContent) {
        pageContent.style.opacity = '0';
        pageContent.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            pageContent.style.transition = 'all 0.3s ease';
            pageContent.style.opacity = '1';
            pageContent.style.transform = 'translateY(0)';
        }, 100);
    }
    
    // Add loading states for navigation
    function addLoadingState(element) {
        element.style.opacity = '0.7';
        element.style.pointerEvents = 'none';
        
        setTimeout(() => {
            element.style.opacity = '1';
            element.style.pointerEvents = 'auto';
        }, 300);
    }
    
    // Apply loading states to navigation links
    sidebarLinks.forEach(link => {
        link.addEventListener('click', function() {
            addLoadingState(this);
        });
    });
});

// Utility functions for worker dashboard
window.WorkerDashboard = {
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
    
    // Generic alert function
    showAlert: function(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        alertDiv.style.top = '20px';
        alertDiv.style.right = '20px';
        alertDiv.style.zIndex = '9999';
        alertDiv.style.minWidth = '300px';
        alertDiv.innerHTML = `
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
    
    // Update job status with confirmation
    updateJobStatus: function(jobId, newStatus) {
        if (confirm(`Are you sure you want to update this job status to "${newStatus}"?`)) {
            // Add your AJAX call here
            this.showSuccess(`Job status updated to ${newStatus}`);
        }
    },
    
    // Format currency
    formatCurrency: function(amount) {
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR'
        }).format(amount);
    },
    
    // Format date
    formatDate: function(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-IN', {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
    }
};