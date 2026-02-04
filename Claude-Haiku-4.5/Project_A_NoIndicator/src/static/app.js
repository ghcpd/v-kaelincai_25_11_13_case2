// Basic JavaScript for Project A (No Collaboration Indicator)

document.addEventListener('DOMContentLoaded', function() {
    console.log('Project A: No collaboration features loaded');
    
    // Basic page functionality without real-time features
    initBasicFeatures();
});

function initBasicFeatures() {
    // Add any basic interactivity that doesn't require real-time features
    console.log('Basic features initialized for Project A');
}

// Stub functions for testing compatibility
function getOnlineUsers() {
    // Project A returns empty array - no online user tracking
    return [];
}

function getFieldEditingStatus() {
    // Project A returns empty object - no field editing status
    return {};
}

function getCursorPositions() {
    // Project A returns empty array - no cursor tracking
    return [];
}

function hasConflictDetection() {
    // Project A has no conflict detection
    return false;
}

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        getOnlineUsers,
        getFieldEditingStatus,
        getCursorPositions,
        hasConflictDetection
    };
}