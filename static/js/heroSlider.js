document.addEventListener("DOMContentLoaded", function () {

    const slides = [
        {
            bg: "/static/images/hero1.jpg",
            title: "Predict Your Energy",
            highlight: "Save the Future",
            desc: "AI-powered energy consumption prediction to reduce cost and save power."
        },
        {
            bg: "/static/images/hero2.jpg",
            title: "Track Energy Usage",
            highlight: "In Real Time",
            desc: "Monitor appliance-level consumption and identify high-usage patterns."
        },
        {
            bg: "/static/images/hero3.jpg",
            title: "Visualize & Analyze",
            highlight: "Smartly",
            desc: "Interactive dashboards and insights for better energy decisions."
        }
    ];

    let index = 0;
    const hero = document.getElementById("hero");
    const heroTitle = document.getElementById("hero-title");
    const heroDesc = document.getElementById("hero-desc");

    function changeSlide() {
        hero.style.opacity = 0;

        setTimeout(() => {
            hero.style.backgroundImage = `url(${slides[index].bg})`;
            heroTitle.innerHTML =
                `${slides[index].title}<br><span>${slides[index].highlight}</span>`;
            heroDesc.innerText = slides[index].desc;
            hero.style.opacity = 1;

            index = (index + 1) % slides.length;
        }, 500);
    }

    changeSlide();
    setInterval(changeSlide, 4000);
});
