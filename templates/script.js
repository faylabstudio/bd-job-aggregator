// আপনার Render সার্ভিসের আসল URL এখানে বসান
const API_BASE_URL = "https://bd-job-aggregator.onrender.com";

const STORAGE_STARS = "bd_jobs_starred_v1";
const STORAGE_REMINDERS = "bd_jobs_reminders_v1";
const STORAGE_THEME = "bd_jobs_theme_v1";

let allJobs = [];
let currentCategory = "ALL";
let starredIds = JSON.parse(localStorage.getItem(STORAGE_STARS) || "[]");
let reminders = JSON.parse(localStorage.getItem(STORAGE_REMINDERS) || "[]");
let activeJobForReminder = null;
let jobChart = null;

// Elements
const jobsContainer = document.getElementById("jobsContainer");
const loadingEl = document.getElementById("loading");
const lastUpdatedEl = document.getElementById("lastUpdated");
const searchInput = document.getElementById("searchInput");
const typeFilter = document.getElementById("typeFilter");
const refreshBtn = document.getElementById("refreshBtn");
const tabBtns = document.querySelectorAll(".tab-btn");
const themeToggle = document.getElementById("themeToggle");

const statTotal = document.getElementById("statTotal");
const statGov = document.getElementById("statGov");
const statPrivate = document.getElementById("statPrivate");
const statStarred = document.getElementById("statStarred");
const reminderCount = document.getElementById("reminderCount");

const reminderDrawer = document.getElementById("reminderDrawer");
const reminderOverlay = document.getElementById("reminderOverlay");
const reminderDrawerBtn = document.getElementById("reminderDrawerBtn");
const closeDrawerBtn = document.getElementById("closeDrawerBtn");
const reminderList = document.getElementById("reminderList");

const reminderModal = document.getElementById("reminderModal");
const modalJobTitle = document.getElementById("modalJobTitle");
const reminderDateInput = document.getElementById("reminderDate");
const reminderNoteInput = document.getElementById("reminderNote");
const cancelModalBtn = document.getElementById("cancelModalBtn");
const saveReminderBtn = document.getElementById("saveReminderBtn");
const toastEl = document.getElementById("toast");

// Theme init
if (localStorage.getItem(STORAGE_THEME) === "dark") {
    document.body.classList.add("dark");
    themeToggle.textContent = "☀️";
}

themeToggle.addEventListener("click", () => {
    const isDark = document.body.classList.toggle("dark");
    themeToggle.textContent = isDark ? "☀️" : "🌙";
    localStorage.setItem(STORAGE_THEME, isDark ? "dark" : "light");
    updateChart();
});

function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    setTimeout(() => toastEl.classList.remove("show"), 2600);
}

function getJobId(job) {
    return `${job.company}|${job.title}|${job.detail_link}`;
}

function saveState() {
    localStorage.setItem(STORAGE_STARS, JSON.stringify(starredIds));
    localStorage.setItem(STORAGE_REMINDERS, JSON.stringify(reminders));
    updateStats();
    updateChart();
    renderReminders();
}

function updateStats() {
    const govCount = allJobs.filter(j => j.category === "GOV").length;
    const privateCount = allJobs.filter(j => j.category === "PRIVATE").length;

    statTotal.textContent = allJobs.length;
    statGov.textContent = govCount;
    statPrivate.textContent = privateCount;
    statStarred.textContent = starredIds.length;
    reminderCount.textContent = reminders.length;
}

function updateChart() {
    const ctx = document.getElementById("jobChart").getContext("2d");
    const govCount = allJobs.filter(j => j.category === "GOV").length;
    const privateCount = allJobs.filter(j => j.category === "PRIVATE").length;
    const starCount = starredIds.length;
    const remCount = reminders.length;
    const isDark = document.body.classList.contains("dark");

    if (jobChart) jobChart.destroy();

    jobChart = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels: ["সরকারি", "বেসরকারি", "স্টার মার্ক", "রিমাইন্ডার"],
            datasets: [{
                data: [govCount, privateCount, starCount, remCount],
                backgroundColor: ["#34d399", "#f472b6", "#fbbf24", "#a78bfa"],
                borderWidth: 2,
                borderColor: isDark ? "#241e31" : "#ffffff"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "62%",
            plugins: {
                legend: {
                    position: "right",
                    labels: {
                        color: isDark ? "#f5f0ff" : "#2d2638",
                        font: { family: "Poppins, Noto Sans Bengali", size: 12 }
                    }
                }
            }
        }
    });
}

async function fetchJobs(forceRefresh = false) {
    loadingEl.style.display = "block";
    jobsContainer.innerHTML = "";

    const endpoint = forceRefresh
        ? `${API_BASE_URL}/api/refresh`
        : `${API_BASE_URL}/api/jobs`;

    try {
        const res = await fetch(endpoint);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        allJobs = data.jobs || [];
        lastUpdatedEl.textContent = data.last_updated || "অজানা";
        updateStats();
        updateChart();
        applyFilters();
        if (forceRefresh) showToast("নতুন ডাটা আপডেট হয়েছে! ✨");
    } catch (err) {
        jobsContainer.innerHTML =
            '<p style="grid-column:1/-1; color:#ef4444; text-align:center;">ডাটা লোড করতে সমস্যা হয়েছে। Render API বা CORS চেক করুন।</p>';
    } finally {
        loadingEl.style.display = "none";
    }
}

function toggleStar(jobId) {
    if (starredIds.includes(jobId)) {
        starredIds = starredIds.filter(id => id !== jobId);
        showToast("স্টার মার্ক সরানো হয়েছে");
    } else {
        starredIds.push(jobId);
        showToast("ফেভারিট লিস্টে সেভ হয়েছে ⭐");
    }
    saveState();
    applyFilters();
}

function openReminderModal(job) {
    activeJobForReminder = job;
    modalJobTitle.textContent = `${job.company} — ${job.title}`;
    reminderDateInput.value = "";
    reminderNoteInput.value = "";
    reminderModal.classList.remove("hidden");
}

function closeReminderModal() {
    reminderModal.classList.add("hidden");
    activeJobForReminder = null;
}

saveReminderBtn.addEventListener("click", () => {
    if (!activeJobForReminder || !reminderDateInput.value) {
        showToast("তারিখ ও সময় সিলেক্ট করো!");
        return;
    }

    const id = getJobId(activeJobForReminder);
    reminders = reminders.filter(r => r.id !== id);
    reminders.push({
        id,
        company: activeJobForReminder.company,
        title: activeJobForReminder.title,
        link: activeJobForReminder.apply_link || activeJobForReminder.detail_link,
        due: reminderDateInput.value,
        note: reminderNoteInput.value.trim()
    });

    saveState();
    closeReminderModal();
    applyFilters();
    showToast("রিমাইন্ডার সেভ হয়েছে ⏰");
});

cancelModalBtn.addEventListener("click", closeReminderModal);

function deleteReminder(id) {
    reminders = reminders.filter(r => r.id !== id);
    saveState();
    applyFilters();
    showToast("রিমাইন্ডার মুছে ফেলা হয়েছে");
}

function renderReminders() {
    if (reminders.length === 0) {
        reminderList.innerHTML =
            '<p style="color:var(--muted); text-align:center; padding:20px 0;">এখনো কোনো রিমাইন্ডার সেট করোনি 🌸</p>';
        return;
    }

    const sorted = [...reminders].sort((a, b) => new Date(a.due) - new Date(b.due));
    reminderList.innerHTML = sorted.map(r => {
        const dt = new Date(r.due).toLocaleString("bn-BD", {
            dateStyle: "medium",
            timeStyle: "short"
        });
        return `
            <div class="reminder-item">
                <h4>${r.company}</h4>
                <p>${r.title}</p>
                <p><strong>📅 ${dt}</strong></p>
                ${r.note ? `<p>📝 ${r.note}</p>` : ""}
                <div class="reminder-item-actions">
                    <a href="${r.link}" target="_blank" rel="noopener noreferrer">লিংক খোলো ↗</a>
                    <button class="btn-del" data-del="${encodeURIComponent(r.id)}">মুছে ফেলো</button>
                </div>
            </div>
        `;
    }).join("");

    reminderList.querySelectorAll(".btn-del").forEach(btn => {
        btn.addEventListener("click", () => {
            deleteReminder(decodeURIComponent(btn.dataset.del));
        });
    });
}

function renderJobs(jobs) {
    if (jobs.length === 0) {
        jobsContainer.innerHTML =
            '<p style="grid-column:1/-1; text-align:center; color:var(--muted);">এই ক্যাটাগরিতে কোনো সার্কুলার পাওয়া যায়নি।</p>';
        return;
    }

    jobsContainer.innerHTML = jobs.map((job, idx) => {
        const id = getJobId(job);
        const isStarred = starredIds.includes(id);
        const hasRem = reminders.some(r => r.id === id);
        const isPdf = job.type === "PDF";
        const isGov = job.category === "GOV";

        const actions = isPdf
            ? `<a href="${job.apply_link}" target="_blank" rel="noopener noreferrer" class="btn btn-pdf">📥 PDF ডাউনলোড</a>`
            : `
                <a href="${job.detail_link}" target="_blank" rel="noopener noreferrer" class="btn btn-detail">বিস্তারিত দেখো</a>
                <a href="${job.apply_link}" target="_blank" rel="noopener noreferrer" class="btn btn-apply">এপ্লাই করো</a>
              `;

        return `
            <div class="job-card" style="animation-delay: ${Math.min(idx * 40, 400)}ms">
                <div>
                    <div class="card-top">
                        <span class="company-name">${job.company}</span>
                        <div class="card-tools">
                            <button class="tool-btn ${isStarred ? "starred" : ""}" data-star="${idx}" title="স্টার মার্ক">
                                ${isStarred ? "⭐" : "☆"}
                            </button>
                            <button class="tool-btn ${hasRem ? "has-reminder" : ""}" data-rem="${idx}" title="রিমাইন্ডার সেট করো">
                                ⏰
                            </button>
                        </div>
                    </div>
                    <div class="badges">
                        <span class="badge ${isGov ? "badge-gov" : "badge-private"}">${isGov ? "সরকারি" : "বেসরকারি"}</span>
                        <span class="badge ${isPdf ? "badge-pdf" : "badge-web"}">${isPdf ? "PDF" : "WEB"}</span>
                    </div>
                    <h2 class="job-title">${job.title}</h2>
                    <p class="job-summary">${job.summary}</p>
                </div>
                <div class="card-actions">
                    ${actions}
                </div>
            </div>
        `;
    }).join("");

    jobsContainer.querySelectorAll("[data-star]").forEach(btn => {
        btn.addEventListener("click", () => {
            const job = jobs[Number(btn.dataset.star)];
            toggleStar(getJobId(job));
        });
    });

    jobsContainer.querySelectorAll("[data-rem]").forEach(btn => {
        btn.addEventListener("click", () => {
            const job = jobs[Number(btn.dataset.rem)];
            openReminderModal(job);
        });
    });
}

function applyFilters() {
    const query = searchInput.value.toLowerCase().trim();
    const type = typeFilter.value;

    const filtered = allJobs.filter(job => {
        const id = getJobId(job);
        const matchesCat =
            currentCategory === "ALL" ||
            (currentCategory === "STARRED" ? starredIds.includes(id) : job.category === currentCategory);
        const matchesType = type === "ALL" || job.type === type;
        const matchesQuery =
            job.title.toLowerCase().includes(query) ||
            job.company.toLowerCase().includes(query);
        return matchesCat && matchesType && matchesQuery;
    });

    renderJobs(filtered);
}

// Drawer controls
function openDrawer() {
    reminderDrawer.classList.add("open");
    reminderOverlay.classList.remove("hidden");
}
function closeDrawer() {
    reminderDrawer.classList.remove("open");
    reminderOverlay.classList.add("hidden");
}

reminderDrawerBtn.addEventListener("click", openDrawer);
closeDrawerBtn.addEventListener("click", closeDrawer);
reminderOverlay.addEventListener("click", closeDrawer);

tabBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        tabBtns.forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentCategory = btn.dataset.category;
        applyFilters();
    });
});

searchInput.addEventListener("input", applyFilters);
typeFilter.addEventListener("change", applyFilters);
refreshBtn.addEventListener("click", () => fetchJobs(true));

renderReminders();
fetchJobs();
