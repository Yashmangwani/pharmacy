// --- Navbar Toggle & Active Link Highlighting ---
document.addEventListener('DOMContentLoaded', function() {
    const menuToggle = document.getElementById('menuToggle');
    const navLinks = document.getElementById('navLinks');
    
    // Mobile menu toggle
    if (menuToggle && navLinks) {
        menuToggle.addEventListener('click', () => {
            navLinks.classList.toggle('open');
        });
        
        // Close menu when a link is clicked
        const links = navLinks.querySelectorAll('a');
        links.forEach(link => {
            link.addEventListener('click', () => {
                navLinks.classList.remove('open');
            });
        });
    }
    
    // Active link detection
    const currentPath = window.location.pathname;
    const navLinkElements = document.querySelectorAll('.nav-link');
    
    navLinkElements.forEach(link => {
        const href = link.getAttribute('href');
        if (href === currentPath || (currentPath.startsWith(href) && href !== '/')) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
});

// --- Analytics Data ---
const revenueValue = document.getElementById('revenueValue');
if (revenueValue) {
    fetch('/api/admin/analytics')
        .then((response) => response.json())
        .then((data) => {
            revenueValue.textContent = `₹ ${Number(data.revenue).toFixed(2)}`;
        })
        .catch(() => {
            revenueValue.textContent = 'Unavailable';
        });
}

/* --- Carousel Logic --- */
document.addEventListener("DOMContentLoaded", () => {
    const slides = document.querySelectorAll(".slide");
    const dots = document.querySelectorAll(".dot");
    const nextBtn = document.getElementById("nextSlide");
    const prevBtn = document.getElementById("prevSlide");
    if (!slides.length) return;

    let currentSlide = 0;
    let slideInterval;

    function goToSlide(index) {
        slides[currentSlide].classList.remove("active");
        if(dots[currentSlide]) dots[currentSlide].classList.remove("active");
        currentSlide = (index + slides.length) % slides.length;
        slides[currentSlide].classList.add("active");
        if(dots[currentSlide]) dots[currentSlide].classList.add("active");
    }

    function nextSlide() {
        goToSlide(currentSlide + 1);
    }

    function prevSlide() {
        goToSlide(currentSlide - 1);
    }

    function startSlideShow() {
        slideInterval = setInterval(nextSlide, 4000);
    }

    function resetSlideShow() {
        clearInterval(slideInterval);
        startSlideShow();
    }

    if (nextBtn) {
        nextBtn.addEventListener("click", () => {
            nextSlide();
            resetSlideShow();
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener("click", () => {
            prevSlide();
            resetSlideShow();
        });
    }

    dots.forEach((dot, index) => {
        dot.addEventListener("click", () => {
            goToSlide(index);
            resetSlideShow();
        });
    });

    startSlideShow();
});

document.addEventListener('DOMContentLoaded', () => {
    const modal = document.getElementById('shipConfirmModal');
    const confirmButton = document.getElementById('confirmShipBtn');
    const openButtons = document.querySelectorAll('.js-ship-btn');

    if (!modal || !confirmButton || !openButtons.length) {
        return;
    }

    let activeForm = null;

    const closeModal = () => {
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        activeForm = null;
    };

    openButtons.forEach((button) => {
        button.addEventListener('click', () => {
            activeForm = button.closest('form');
            modal.classList.add('open');
            modal.setAttribute('aria-hidden', 'false');
        });
    });

    modal.querySelectorAll('[data-close-ship-modal]').forEach((element) => {
        element.addEventListener('click', closeModal);
    });

    confirmButton.addEventListener('click', () => {
        if (activeForm) {
            const hiddenStatus = activeForm.querySelector('input[name="status"]');
            if (hiddenStatus) {
                hiddenStatus.value = 'Shipped';
            }
            activeForm.submit();
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && modal.classList.contains('open')) {
            closeModal();
        }
    });
});

document.addEventListener('DOMContentLoaded', () => {
    const modal = document.getElementById('prescriptionPreviewModal');
    const previewBody = document.getElementById('prescriptionPreviewBody');
    const previewName = document.getElementById('prescriptionPreviewName');
    const openButtons = document.querySelectorAll('.js-prescription-btn');

    if (!modal || !previewBody || !previewName || !openButtons.length) {
        return;
    }

    const closeModal = () => {
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        previewBody.innerHTML = '';
        previewName.textContent = '';
    };

    openButtons.forEach((button) => {
        button.addEventListener('click', () => {
            const url = button.dataset.prescriptionUrl;
            const name = button.dataset.prescriptionName || 'Prescription';
            const type = button.dataset.prescriptionType || 'image';

            previewName.textContent = name;
            if (type === 'pdf') {
                previewBody.innerHTML = `<iframe src="${url}" title="${name}"></iframe>`;
            } else {
                previewBody.innerHTML = `<img src="${url}" alt="${name}">`;
            }

            modal.classList.add('open');
            modal.setAttribute('aria-hidden', 'false');
        });
    });

    modal.querySelectorAll('[data-close-prescription-modal]').forEach((element) => {
        element.addEventListener('click', closeModal);
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && modal.classList.contains('open')) {
            closeModal();
        }
    });
});

