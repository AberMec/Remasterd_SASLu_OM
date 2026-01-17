document.addEventListener("DOMContentLoaded", function () {
  const agentImages = document.querySelectorAll(".agent-image");
  agentImages.forEach((img) => {
    const photoUrl = img.getAttribute("data-agent-photo");
    img.style.backgroundImage = `url('${photoUrl}')`;
  });
});
