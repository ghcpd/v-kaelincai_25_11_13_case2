// Enhanced JavaScript for Project B (Real-Time Collaboration Features)

document.addEventListener('DOMContentLoaded', function() {
    console.log('Project B: Real-time collaboration features loaded');
    
    // Initialize enhanced features
    initEnhancedFeatures();
});

function initEnhancedFeatures() {
    console.log('Enhanced features initialized for Project B');
    
    // Setup error handling for WebSocket
    window.addEventListener('online', handleNetworkOnline);
    window.addEventListener('offline', handleNetworkOffline);
    
    // Setup page visibility handling for reconnection
    document.addEventListener('visibilitychange', handleVisibilityChange);
}

function handleNetworkOnline() {
    console.log('Network is back online');
    if (window.collaboration && window.collaboration.connectionStatus !== 'connected') {
        window.collaboration.connect();
    }
}

function handleNetworkOffline() {
    console.log('Network went offline');
    if (window.collaboration) {
        window.collaboration.updateConnectionStatus('disconnected');
    }
}

function handleVisibilityChange() {
    if (!document.hidden && window.collaboration && window.collaboration.connectionStatus !== 'connected') {
        // Page became visible and we're not connected, try to reconnect
        setTimeout(() => {
            window.collaboration.connect();
        }, 1000);
    }
}

// Enhanced functions for testing and compatibility
function getOnlineUsers() {
    // Project B returns actual online users from collaboration manager
    return window.collaboration ? window.collaboration.getOnlineUsers() : [];
}

function getFieldEditingStatus() {
    // Project B returns actual field editing status
    return window.collaboration ? window.collaboration.getFieldEditingStatus() : {};
}

function getCursorPositions() {
    // Project B returns actual cursor positions
    return window.collaboration ? window.collaboration.getCursorPositions() : [];
}

function hasConflictDetection() {
    // Project B has conflict detection
    return true;
}

// Additional utility functions for Project B
function getCurrentCollaborationState() {
    if (!window.collaboration) return null;
    
    return {
        connected: window.collaboration.connectionStatus === 'connected',
        online_users: window.collaboration.onlineUsers,
        editing_status: window.collaboration.editingStatus,
        cursor_positions: window.collaboration.cursorPositions,
        conflicts: window.collaboration.conflicts,
        page: window.collaboration.currentPage,
        page_id: window.collaboration.currentPageId
    };
}

function simulateUserAction(action, data) {
    // For testing purposes - simulate user actions
    if (!window.collaboration) return false;
    
    switch (action) {
        case 'start_editing':
            window.collaboration.startEditing(data.field);
            return true;
        case 'end_editing':
            window.collaboration.endEditing(data.field);
            return true;
        case 'move_cursor':
            window.collaboration.updateCursor(data.pos, data.line, data.col);
            return true;
        case 'resolve_conflict':
            window.collaboration.resolveConflicts();
            return true;
        default:
            return false;
    }
}

function getCollaborationMetrics() {
    // Return metrics for testing and monitoring
    if (!window.collaboration) return null;
    
    return {
        connection_status: window.collaboration.connectionStatus,
        reconnect_attempts: window.collaboration.reconnectAttempts,
        online_users_count: window.collaboration.onlineUsers.length,
        active_editing_sessions: Object.keys(window.collaboration.editingStatus).length,
        active_conflicts: window.collaboration.conflicts.length,
        cursor_tracking_active: window.collaboration.cursorPositions.length > 0
    };
}

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        getOnlineUsers,
        getFieldEditingStatus,
        getCursorPositions,
        hasConflictDetection,
        getCurrentCollaborationState,
        simulateUserAction,
        getCollaborationMetrics
    };
}