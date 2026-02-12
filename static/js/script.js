/**
 * SECUREWATCH - CLIENT SIDE LOGIC
 * Handles dashboard updates, mock data generation for demo, and user interaction.
 */

// CONFIGURATION
const USE_MOCK_DATA = false; // Set to FALSE when connecting to real Python backend
const POLLING_INTERVAL = 2000; // ms

// STATE
let activeAlert = null;
let alertHistory = [];
let nextAlertId = 1001;

document.addEventListener("DOMContentLoaded", function () {
    console.log("System Initialized: [SECUREWATCH v2.4]");
    startClock();

    if (USE_MOCK_DATA) {
        console.warn("MODE: SIMULATION / MOCK DATA");
        // Start generating random alerts every 5-10 seconds
        setInterval(generateMockAlert, 7000);
    } else {
        // Start polling real backend
        setInterval(fetchEvents, POLLING_INTERVAL);
        fetchEvents(); // Initial load
    }
});

/**
 * FETCH EVENTS FROM BACKEND
 */
let lastEventId = 0;

function fetchEvents() {
    fetch('/api/events')
        .then(response => response.json())
        .then(data => {
            // Data comes in descending order (newest first)
            // Reverse to process oldest to newest if we want to add them sequentially, 
            // but actually we just want to find new ones.

            const newEvents = data.filter(e => e.id > lastEventId);

            // Process new events (from oldest of the new set to newest)
            newEvents.reverse().forEach(event => {
                // Add recommendation logic (since it's not in DB)
                event.recommendation = getRecommendation(event.object_name, event.threat_level);

                addAlertToUI(event);
                lastEventId = Math.max(lastEventId, event.id);

                // Play sound for high threat
                if (event.threat_level === 'HIGH') {
                    playSoundEffect();
                }
            });
        })
        .catch(err => console.error("API Error:", err));
}

function getRecommendation(name, level) {
    if (level === 'HIGH') return "Dispatch Security Team Immediately.";
    if (name.toLowerCase().includes('bag')) return "Verify owner identity.";
    return "Observe and report if suspicious.";
}

/**
 * GENERATE RANDOM MOCK ALERTS (DEMO MODE)
 */
function generateMockAlert() {
    const objectTypes = [
        { name: "Knife-like Object", threat: "HIGH", conf: 0.88, rec: "Weapon Detected" },
        { name: "Handgun (Pistol)", threat: "HIGH", conf: 0.92, rec: "Firearm Detected - ALERT" },
        { name: "Suspicious Bag", threat: "MEDIUM", conf: 0.75, rec: "Unattended Object" },
        { name: "Crowbar / Tool", threat: "MEDIUM", conf: 0.65, rec: "Potential Burglary Tool" },
        { name: "Unknown Object", threat: "LOW", conf: 0.45, rec: "Low Confidence - Verify" }
    ];

    const randomObj = objectTypes[Math.floor(Math.random() * objectTypes.length)];
    const newAlert = {
        id: nextAlertId++,
        object_name: randomObj.name,
        threat_level: randomObj.threat,
        confidence: randomObj.conf,
        recommendation: randomObj.rec,
        timestamp: new Date().toLocaleTimeString(),
        status: 'Pending',
        zone: ['Entrance Gate', 'Lobby A', 'Perimeter Fence'][Math.floor(Math.random() * 3)]
    };

    console.log("New Threat Detected:", newAlert.object_name);
    addAlertToUI(newAlert);

    // Play sound if High threat
    if (newAlert.threat_level === 'HIGH') {
        playSoundEffect();
    }
}

/**
 * UI LOGIC: Add Alert to the horizontal list
 */
function addAlertToUI(alertData) {
    alertHistory.unshift(alertData);
    if (alertHistory.length > 10) alertHistory.pop(); // Keep last 10

    const container = document.getElementById('recent-alerts-container');

    // Remove "Waiting..." text if present
    if (container.children.length === 1 && container.children[0].classList.contains('text-muted')) {
        container.innerHTML = '';
    }

    const colClass = alertData.threat_level === 'HIGH' ? 'text-danger' :
        (alertData.threat_level === 'MEDIUM' ? 'text-warning' : 'text-success');

    const borderClass = alertData.threat_level === 'HIGH' ? 'border-danger' : 'border-secondary';

    const cardHtml = `
        <div class="alert-card-thumb p-2 ${borderClass}" onclick="loadAlertDetails(${alertData.id})" id="alert-card-${alertData.id}">
            <div class="d-flex justify-content-between mb-1">
                <span class="badge bg-dark border border-secondary text-xs">${alertData.timestamp}</span>
                <span class="badge ${alertData.threat_level === 'HIGH' ? 'bg-danger' : 'bg-secondary'} text-xs">${alertData.threat_level}</span>
            </div>
            <div class="fw-bold text-light small text-truncate">${alertData.object_name}</div>
            <div class="text-xs ${colClass}">${(alertData.confidence * 100).toFixed(0)}% Confidence</div>
        </div>
    `;

    container.insertAdjacentHTML('afterbegin', cardHtml);
    updateBadgeCount();

    // Auto-load high priority alerts if nothing is currently selected
    if (!activeAlert || alertData.threat_level === 'HIGH') {
        loadAlertDetails(alertData.id);
    }
}

/**
 * UI LOGIC: Load details into the Right Panel
 */
function loadAlertDetails(id) {
    const alert = alertHistory.find(a => a.id === id);
    if (!alert) return;

    activeAlert = alert;

    // Highlight selected card
    document.querySelectorAll('.alert-card-thumb').forEach(el => el.classList.remove('active-alert'));
    const card = document.getElementById(`alert-card-${id}`);
    if (card) card.classList.add('active-alert');

    // Hide placeholder, Show Content
    document.getElementById('no-alert-placeholder').classList.add('d-none');
    document.getElementById('active-alert-content').classList.remove('d-none');

    // Fill Data
    document.getElementById('alert-object-name').innerText = alert.object_name;
    document.getElementById('alert-confidence').innerText = `Confidence: ${(alert.confidence * 100).toFixed(1)}%`;
    document.getElementById('alert-level').innerText = alert.threat_level;
    document.getElementById('alert-recommendation').innerText = alert.recommendation;

    // Color coding
    const levelEl = document.getElementById('alert-level');
    levelEl.className = 'fw-bold';
    if (alert.threat_level === 'HIGH') levelEl.classList.add('text-danger');
    else if (alert.threat_level === 'MEDIUM') levelEl.classList.add('text-warning');
    else levelEl.classList.add('text-success');

    // Update Top Right Badge
    const badge = document.getElementById('threat-badge');
    badge.innerText = alert.threat_level === 'HIGH' ? 'CRITICAL THREAT' : 'ANALYZING';
    badge.className = `badge bg-black border blink ${alert.threat_level === 'HIGH' ? 'text-danger border-danger' : 'text-warning border-warning'}`;
}

/**
 * ACTION: Confirm Threat
 */
function confirmThreat() {
    if (!activeAlert) return;

    if (!USE_MOCK_DATA) {
        fetch(`/api/verify/${activeAlert.id}`, { method: 'POST' })
            .then(res => res.json())
            .then(data => console.log("Verified:", data))
            .catch(err => console.error(err));
    }

    alert("CONFIRMED: Dispathcing verification team to " + activeAlert.zone);
    markAlertResolved();
}

/**
 * ACTION: Ignore Threat
 */
function ignoreThreat() {
    if (!activeAlert) return;

    if (!USE_MOCK_DATA) {
        fetch(`/api/dismiss/${activeAlert.id}`, { method: 'POST' })
            .then(res => res.json())
            .then(data => console.log("Dismissed:", data))
            .catch(err => console.error(err));
    }

    markAlertResolved();
}

function markAlertResolved() {
    // UI Cleanup
    document.getElementById('no-alert-placeholder').classList.remove('d-none');
    document.getElementById('active-alert-content').classList.add('d-none');

    // Remove from list for demo visual cleanliness (optional) or just dim it
    const card = document.getElementById(`alert-card-${activeAlert.id}`);
    if (card) {
        card.style.opacity = '0.4';
        card.style.pointerEvents = 'none';
    }

    activeAlert = null;
    document.getElementById('threat-badge').innerText = 'MONITORING';
    document.getElementById('threat-badge').className = 'badge bg-black border border-success text-success';
}

function markUncertain() {
    confirm("Mark object as uncertain and request re-scan?");
}

// UTILS
function startClock() {
    setInterval(() => {
        const now = new Date();
        document.getElementById('system-clock').innerText = now.toLocaleTimeString();
    }, 1000);
}

function updateBadgeCount() {
    // Count pending alerts
    const count = alertHistory.filter(a => a.status === 'Pending').length;
    document.getElementById('nav-alert-badge').innerText = count;
}

function playSoundEffect() {
    const audio = document.getElementById('alert-audio');
    if (audio) {
        audio.currentTime = 0;
        audio.play().catch(e => console.log("Audio autoplay blocked by browser policy"));
    }
}
