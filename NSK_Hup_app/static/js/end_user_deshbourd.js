document.addEventListener('DOMContentLoaded', function() {
    // Initialize news carousel
    initNewsCarousel();
    
    // Set up event listeners
    setupEventListeners();
    
    // Handle active navigation
    setActiveNav();
    
    // Add loading state management
    setupLoadingStates();

        initMobileFeatures();
});

function initNewsCarousel() {
    const dots = document.querySelectorAll('.dot');
    const newsItems = document.querySelectorAll('.news-item');
    
    if (newsItems.length === 0) return;
    
    let currentSlide = 0;
    let carouselInterval;
    
    // Show first news item
    newsItems[0].style.display = 'block';
    
    // Function to show specific slide
    function showSlide(index) {
        // Hide all slides
        newsItems.forEach(item => {
            item.style.display = 'none';
        });
        
        // Remove active class from all dots
        dots.forEach(dot => {
            dot.classList.remove('active');
        });
        
        // Show selected slide
        newsItems[index].style.display = 'block';
        dots[index].classList.add('active');
        currentSlide = index;
    }
    
    // Function to rotate to next slide
    function nextSlide() {
        const nextIndex = (currentSlide + 1) % newsItems.length;
        showSlide(nextIndex);
    }
    
    // Set up dot click handlers
    dots.forEach((dot, index) => {
        dot.addEventListener('click', () => {
            clearInterval(carouselInterval);
            showSlide(index);
            startAutoRotation();
        });
    });
    
    // Start auto rotation
    function startAutoRotation() {
        carouselInterval = setInterval(nextSlide, 5000); // Change slide every 5 seconds
    }
    
    startAutoRotation();
    
    // Pause auto rotation on hover
    const newsSection = document.querySelector('.news-section');
    if (newsSection) {
        newsSection.addEventListener('mouseenter', () => {
            clearInterval(carouselInterval);
        });
        
        newsSection.addEventListener('mouseleave', () => {
            startAutoRotation();
        });
    }
}

function setupEventListeners() {
    // Quick links hover effect
    const quickLinks = document.querySelectorAll('.links-grid a');
    quickLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px) scale(1.05)';
        });
        
        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
        
        // Add click handler for quick links
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const title = this.getAttribute('title');
            showNotification(`Opening ${title}...`);
        });
    });
    
    // Event items click handler
    const eventItems = document.querySelectorAll('.event-item');
    eventItems.forEach(item => {
        item.addEventListener('click', function() {
            const eventText = this.querySelector('span:last-child').textContent;
            showNotification(`Event details: ${eventText}`);
        });
    });
    
    // Profile link handler
    const profileLink = document.querySelector('.profile-link');
    if (profileLink) {
        profileLink.addEventListener('click', function(e) {
            e.preventDefault();
            showProfileModal();
        });
    }
    
    // Navigation links
    const navLinks = document.querySelectorAll('.navbar a:not(.profile-link)');
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const sectionName = this.querySelector('i').className.split(' ')[1].replace('fa-', '');
            showNotification(`Navigating to ${sectionName} section...`);
            
            // Update active state
            navLinks.forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });
    
    // Mobile menu toggle
    const menuToggle = document.querySelector('.menu-toggle');
    if (menuToggle) {
        menuToggle.addEventListener('click', function() {
            const navbar = document.querySelector('.navbar');
            navbar.classList.toggle('active');
            this.innerHTML = navbar.classList.contains('active') 
                ? '<i class="fas fa-times"></i>' 
                : '<i class="fas fa-bars"></i>';
        });
    }
}

function setActiveNav() {
    // Set active navigation based on current page or section
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.navbar a');
    
    navLinks.forEach(link => {
        const linkHref = link.getAttribute('href');
        if (linkHref === currentPath || (currentPath === '/' && linkHref === '#')) {
            link.classList.add('active');
        }
    });
}

function setupLoadingStates() {
    // Global loading functions
    window.showLoading = function() {
        const spinner = document.getElementById('loadingSpinner');
        if (spinner) {
            spinner.style.display = 'block';
        }
    };
    
    window.hideLoading = function() {
        const spinner = document.getElementById('loadingSpinner');
        if (spinner) {
            spinner.style.display = 'none';
        }
    };
    
    // Show loading for async operations
    document.querySelectorAll('a[data-loading="true"]').forEach(link => {
        link.addEventListener('click', () => {
            showLoading();
        });
    });
}

function showNotification(message, type = 'info') {
    // Remove existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(notification => {
        notification.remove();
    });
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'error' ? '#f44336' : type === 'success' ? '#4CAF50' : '#2196F3'};
        color: white;
        padding: 15px 20px;
        border-radius: 5px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        z-index: 9999;
        animation: slideIn 0.3s ease;
        max-width: 300px;
    `;
    
    // Add animation
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes slideOut {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(100%); opacity: 0; }
        }
    `;
    document.head.appendChild(style);
    
    document.body.appendChild(notification);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            notification.remove();
            style.remove();
        }, 300);
    }, 3000);
}

function showProfileModal() {
    // Create modal
    const modal = document.createElement('div');
    modal.className = 'profile-modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3>User Profile</h3>
                <button class="close-modal">&times;</button>
            </div>
            <div class="modal-body">
                <div class="profile-info">
                    <div class="avatar">
                        <i class="fas fa-user-circle"></i>
                    </div>
                    <div class="details">
                        <h4>{{ user.get_full_name }}</h4>
                        <p><strong>Email:</strong> {{ user.email }}</p>
                        <p><strong>Department:</strong> {{ user.profile.department|default:"Not specified" }}</p>
                        <p><strong>Role:</strong> {{ user.profile.get_user_role|title }}</p>
                    </div>
                </div>
                <div class="modal-actions">
                    <button class="btn btn-primary">Edit Profile</button>
                    <button class="btn btn-secondary">Change Password</button>
                    <a href="/logout/" class="btn btn-danger">Logout</a>
                </div>
            </div>
        </div>
    `;
    
    // Add modal styles
    modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0,0,0,0.5);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 10000;
        animation: fadeIn 0.3s ease;
    `;
    
    const modalContent = modal.querySelector('.modal-content');
    modalContent.style.cssText = `
        background: white;
        border-radius: 15px;
        padding: 20px;
        max-width: 400px;
        width: 90%;
        animation: scaleIn 0.3s ease;
    `;
    
    // Add animations
    const style = document.createElement('style');
    style.textContent = `
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        @keyframes scaleIn {
            from { transform: scale(0.9); opacity: 0; }
            to { transform: scale(1); opacity: 1; }
        }
        .profile-info {
            display: flex;
            gap: 20px;
            align-items: center;
            margin-bottom: 20px;
        }
        .avatar {
            font-size: 4rem;
            color: #667eea;
        }
        .details h4 {
            margin: 0 0 10px 0;
            color: #333;
        }
        .details p {
            margin: 5px 0;
            color: #666;
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        .close-modal {
            background: none;
            border: none;
            font-size: 1.5rem;
            cursor: pointer;
            color: #999;
        }
        .modal-actions {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }
        .btn {
            padding: 10px 20px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-weight: 500;
            text-decoration: none;
            text-align: center;
            transition: all 0.3s ease;
        }
        .btn-primary {
            background: #667eea;
            color: white;
        }
        .btn-secondary {
            background: #f0f0f0;
            color: #333;
        }
        .btn-danger {
            background: #dc3545;
            color: white;
        }
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 10px rgba(0,0,0,0.1);
        }
    `;
    
    document.head.appendChild(style);
    document.body.appendChild(modal);
    
    // Close modal handlers
    const closeModal = modal.querySelector('.close-modal');
    closeModal.addEventListener('click', () => {
        modal.remove();
        style.remove();
    });
    
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.remove();
            style.remove();
        }
    });
}

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Escape closes modals
    if (e.key === 'Escape') {
        const modal = document.querySelector('.profile-modal');
        if (modal) {
            modal.remove();
        }
    }
    
    // Spacebar pauses/resumes carousel
    if (e.key === ' ' && e.target === document.body) {
        e.preventDefault();
        const newsSection = document.querySelector('.news-section');
        if (newsSection) {
            newsSection.dispatchEvent(new Event('mouseenter'));
            setTimeout(() => {
                newsSection.dispatchEvent(new Event('mouseleave'));
            }, 3000);
        }
    }
});

// News Slider Functionality
document.addEventListener('DOMContentLoaded', function() {
    const newsSlider = {
        track: document.getElementById('newsSliderTrack'),
        prevBtn: document.getElementById('prevNews'),
        nextBtn: document.getElementById('nextNews'),
        dotsContainer: document.getElementById('sliderDots'),
        slides: document.querySelectorAll('.news-slide'),
        currentSlide: 0,
        slidesPerView: 4,
        autoSlideInterval: null,
        autoSlideDelay: 2000, // 2 seconds
        
        init: function() {
            if (!this.track || this.slides.length === 0) return;
            
            this.setSlidesPerView();
            this.createDots();
            this.updateSlider();
            this.setupEventListeners();
            this.startAutoSlide();
        },
        
        setSlidesPerView: function() {
            const width = window.innerWidth;
            if (width <= 768) {
                this.slidesPerView = 1;
            } else if (width <= 992) {
                this.slidesPerView = 2;
            } else if (width <= 1200) {
                this.slidesPerView = 3;
            } else {
                this.slidesPerView = 4;
            }
        },
        
        createDots: function() {
            if (!this.dotsContainer) return;
            
            const totalSlides = Math.max(1, this.slides.length - this.slidesPerView + 1);
            this.dotsContainer.innerHTML = '';
            
            for (let i = 0; i < totalSlides; i++) {
                const dot = document.createElement('div');
                dot.className = 'dot';
                if (i === 0) dot.classList.add('active');
                dot.addEventListener('click', () => {
                    this.goToSlide(i);
                    this.resetAutoSlide();
                });
                this.dotsContainer.appendChild(dot);
            }
        },
        
        updateSlider: function() {
            if (!this.track) return;
            
            const slideWidth = this.slides[0]?.offsetWidth || 0;
            const gap = 20; // Match CSS gap
            const translateX = -this.currentSlide * (slideWidth + gap);
            
            this.track.style.transform = `translateX(${translateX}px)`;
            
            // Update button states
            this.prevBtn.disabled = this.currentSlide === 0;
            this.nextBtn.disabled = this.currentSlide >= this.slides.length - this.slidesPerView;
            
            // Update dots
            const dots = document.querySelectorAll('.dot');
            dots.forEach((dot, index) => {
                dot.classList.toggle('active', index === this.currentSlide);
            });
        },
        
        goToSlide: function(slideIndex) {
            const maxSlide = Math.max(0, this.slides.length - this.slidesPerView);
            this.currentSlide = Math.max(0, Math.min(slideIndex, maxSlide));
            this.updateSlider();
        },
        
        nextSlide: function() {
            const maxSlide = this.slides.length - this.slidesPerView;
            if (this.currentSlide < maxSlide) {
                this.currentSlide++;
            } else {
                this.currentSlide = 0; // Loop back to start
            }
            this.updateSlider();
        },
        
        prevSlide: function() {
            if (this.currentSlide > 0) {
                this.currentSlide--;
            } else {
                this.currentSlide = Math.max(0, this.slides.length - this.slidesPerView); // Loop to end
            }
            this.updateSlider();
        },
        
        setupEventListeners: function() {
            // Navigation buttons
            if (this.prevBtn) {
                this.prevBtn.addEventListener('click', () => {
                    this.prevSlide();
                    this.resetAutoSlide();
                });
            }
            
            if (this.nextBtn) {
                this.nextBtn.addEventListener('click', () => {
                    this.nextSlide();
                    this.resetAutoSlide();
                });
            }
            
            // View All News button
            const viewAllBtn = document.getElementById('viewAllNews');
            if (viewAllBtn) {
                viewAllBtn.addEventListener('click', (e) => {
                    e.preventDefault();
                    // Redirect to all news page (you need to create this URL)
                    window.location.href = '/news/';
                });
            }
            
            // Window resize
            window.addEventListener('resize', () => {
                this.setSlidesPerView();
                this.createDots();
                this.updateSlider();
            });
            
            // Pause auto-slide on hover
            if (this.track) {
                this.track.addEventListener('mouseenter', () => {
                    this.stopAutoSlide();
                });
                
                this.track.addEventListener('mouseleave', () => {
                    this.startAutoSlide();
                });
            }
        },
        
        startAutoSlide: function() {
            this.stopAutoSlide(); // Clear existing interval
            this.autoSlideInterval = setInterval(() => {
                this.nextSlide();
            }, this.autoSlideDelay);
        },
        
        stopAutoSlide: function() {
            if (this.autoSlideInterval) {
                clearInterval(this.autoSlideInterval);
                this.autoSlideInterval = null;
            }
        },
        
        resetAutoSlide: function() {
            this.stopAutoSlide();
            this.startAutoSlide();
        }
    };
    
    // Initialize news slider
    newsSlider.init();
    
    // Add smooth loading for news cards
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.1
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);
    
    // Observe each news card for animation
    document.querySelectorAll('.news-card').forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
        observer.observe(card);
    });
});

