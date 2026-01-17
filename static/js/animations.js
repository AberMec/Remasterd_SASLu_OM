// ==========================================
// ANIMATIONS.JS - Interactive Animations
// ==========================================

// Initialize AOS (Animate On Scroll)
document.addEventListener("DOMContentLoaded", function () {
  AOS.init({
    duration: 800,
    easing: "ease-in-out",
    once: true,
    offset: 100,
    delay: 100,
  });
});

// Parallax Effect for Hero Section
let lastScrollTop = 0;
const parallaxBg = document.querySelector(".parallax-bg");
const header = document.querySelector(".header");

window.addEventListener("scroll", function () {
  const scrolled = window.pageYOffset;

  // Parallax background effect
  if (parallaxBg) {
    const speed = 0.5;
    parallaxBg.style.transform = `translateY(${scrolled * speed}px)`;
  }

  // Header background on scroll
  if (scrolled > 100) {
    header.classList.add("scrolled");
  } else {
    header.classList.remove("scrolled");
  }

  lastScrollTop = scrolled;
});

// Optimized Parallax with RequestAnimationFrame
let ticking = false;
let scrollPos = 0;

window.addEventListener("scroll", function () {
  scrollPos = window.scrollY;

  if (!ticking) {
    window.requestAnimationFrame(function () {
      updateParallax(scrollPos);
      ticking = false;
    });
    ticking = true;
  }
});

function updateParallax(scrollPos) {
  if (parallaxBg) {
    parallaxBg.style.transform = `translateY(${scrollPos * 0.5}px)`;
  }
}

// Animated Counter for Stats
function animateCounter(element, target, suffix = "") {
  let current = 0;
  const increment = target / 100;
  const duration = 2000;
  const stepTime = duration / 100;

  const timer = setInterval(() => {
    current += increment;
    if (current >= target) {
      element.textContent = target + suffix;
      clearInterval(timer);
    } else {
      element.textContent = Math.floor(current) + suffix;
    }
  }, stepTime);
}

// Trigger counter animation when stats section is visible
const observerOptions = {
  threshold: 0.5,
  rootMargin: "0px",
};

const statObserver = new IntersectionObserver(function (entries) {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      const statNumbers = entry.target.querySelectorAll(".stat-number");
      statNumbers.forEach((stat) => {
        const target = parseInt(stat.getAttribute("data-target"));
        const suffix = stat.textContent.includes("%") ? "%" : "+";
        animateCounter(stat, target, suffix);
      });
      statObserver.unobserve(entry.target);
    }
  });
}, observerOptions);

const statsSection = document.querySelector(".stat-item");
if (statsSection && statsSection.parentElement) {
  statObserver.observe(statsSection.parentElement.parentElement);
}

// Section Title Underline Animation
const sectionObserver = new IntersectionObserver(function (entries) {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      const title = entry.target.querySelector("h2");
      if (title) {
        setTimeout(() => {
          title.classList.add("animated");
        }, 200);
      }
    }
  });
}, observerOptions);

document.querySelectorAll(".section-title").forEach((section) => {
  sectionObserver.observe(section);
});

// Smooth Scroll for Anchor Links
document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
  anchor.addEventListener("click", function (e) {
    e.preventDefault();
    const target = document.querySelector(this.getAttribute("href"));
    if (target) {
      target.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
  });
});

// Property Card Image Parallax on Hover
document.querySelectorAll(".property-card").forEach((card) => {
  card.addEventListener("mousemove", function (e) {
    const rect = card.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const centerX = rect.width / 2;
    const centerY = rect.height / 2;

    const percentX = (x - centerX) / centerX;
    const percentY = (y - centerY) / centerY;

    const image = card.querySelector(".property-image");
    if (image) {
      image.style.transform = `scale(1.05) translate(${percentX * 10}px, ${
        percentY * 10
      }px)`;
    }
  });

  card.addEventListener("mouseleave", function () {
    const image = card.querySelector(".property-image");
    if (image) {
      image.style.transform = "scale(1) translate(0, 0)";
    }
  });
});

// Loading Animation for Images
document.querySelectorAll(".property-image").forEach((img) => {
  const bgImage = img.style.backgroundImage;
  if (bgImage) {
    const imageUrl = bgImage.slice(4, -1).replace(/"/g, "");
    const tempImg = new Image();
    tempImg.onload = function () {
      img.classList.add("loaded");
    };
    tempImg.src = imageUrl;
  }
});

// Add ripple effect to buttons
document.querySelectorAll(".btn-animated").forEach((button) => {
  button.addEventListener("click", function (e) {
    const ripple = document.createElement("span");
    const rect = button.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = e.clientX - rect.left - size / 2;
    const y = e.clientY - rect.top - size / 2;

    ripple.style.width = ripple.style.height = size + "px";
    ripple.style.left = x + "px";
    ripple.style.top = y + "px";
    ripple.classList.add("ripple");

    button.appendChild(ripple);

    setTimeout(() => {
      ripple.remove();
    }, 600);
  });
});

// Performance optimization: Debounce scroll events
function debounce(func, wait) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

// Apply debounce to heavy scroll operations
const debouncedScroll = debounce(function () {
  // Heavy scroll operations here
  console.log("Debounced scroll");
}, 100);

window.addEventListener("scroll", debouncedScroll);
