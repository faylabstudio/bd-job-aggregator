let allJobs = [];
let currentCategory = 'ALL';

const jobsContainer = document.getElementById('jobsContainer');
const loadingEl = document.getElementById('loading');
const lastUpdatedEl = document.getElementById('lastUpdated');
const searchInput = document.getElementById('searchInput');
const typeFilter = document.getElementById('typeFilter');
const refreshBtn = document.getElementById('refreshBtn');
const tabBtns = document.querySelectorAll('.tab-btn');

async function fetchJobs(forceRefresh = false) {
    loadingEl.style.display = 'block';
    jobsContainer.innerHTML = '';

    const endpoint = forceRefresh ? '/api/refresh' : '/api/jobs';
    try {
        const res = await fetch(endpoint);
        const data = await res.json();
        allJobs = data.jobs || [];
        lastUpdatedEl.textContent = data.last_updated || 'অজানা';
        applyFilters();
    } catch (err) {
        jobsContainer.innerHTML = '<p style="color:red; text-align:center;">ডাটা লোড করতে সমস্যা হয়েছে। আবার চেষ্টা করুন।</p>';
    } finally {
        loadingEl.style.display = 'none';
    }
}

function renderJobs(jobs) {
    if (jobs.length === 0) {
        jobsContainer.innerHTML = '<p style="grid-column: 1/-1; text-align:center;">এই ক্যাটাগরিতে কোনো সার্কুলার পাওয়া যায়নি।</p>';
        return;
    }

    jobsContainer.innerHTML = jobs.map(job => {
        const isPdf = job.type === 'PDF';
        const isGov = job.category === 'GOV';
        
        const catBadge = isGov
            ? '<span class="badge badge-gov">সরকারি</span>'
            : '<span class="badge badge-private">বেসরকারি</span>';
        const typeBadge = isPdf
            ? '<span class="badge badge-pdf">PDF</span>'
            : '<span class="badge badge-web">WEB</span>';

        const actions = isPdf
            ? `<a href="${job.apply_link}" target="_blank" class="btn btn-pdf">📥 PDF ডাউনলোড</a>`
            : `
                <a href="${job.detail_link}" target="_blank" class="btn btn-detail">বিস্তারিত দেখুন</a>
                <a href="${job.apply_link}" target="_blank" class="btn btn-apply">এপ্লাই করুন</a>
              `;

        return `
            <div class="job-card">
                <div>
                    <div class="card-header">
                        <span class="company-name">${job.company}</span>
                        <div style="display:flex; gap:5px;">${catBadge}${typeBadge}</div>
                    </div>
                    <h2 class="job-title">${job.title}</h2>
                    <p class="job-summary">${job.summary}</p>
                </div>
                <div class="card-actions">
                    ${actions}
                </div>
            </div>
        `;
    }).join('');
}

function applyFilters() {
    const query = searchInput.value.toLowerCase();
    const type = typeFilter.value;

    const filtered = allJobs.filter(job => {
        const matchesCat = currentCategory === 'ALL' || job.category === currentCategory;
        const matchesType = type === 'ALL' || job.type === type;
        const matchesQuery = job.title.toLowerCase().includes(query) || job.company.toLowerCase().includes(query);
        return matchesCat && matchesType && matchesQuery;
    });

    renderJobs(filtered);
}

tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        tabBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentCategory = btn.dataset.category;
        applyFilters();
    });
});

searchInput.addEventListener('input', applyFilters);
typeFilter.addEventListener('change', applyFilters);
refreshBtn.addEventListener('click', () => fetchJobs(true));

fetchJobs();
