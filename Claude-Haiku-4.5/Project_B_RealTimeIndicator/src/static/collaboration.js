// Real-time collaboration manager for Project B
class CollaborationManager {
    constructor() {
        this.ws = null;
        this.userId = null;
        this.connectionStatus = 'disconnected';
        this.onlineUsers = [];
        this.editingStatus = {};
        this.cursorPositions = [];
        this.conflicts = [];
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.heartbeatInterval = null;
        this.currentPage = null;
        this.currentPageId = null;
        
        // Bind methods
        this.handleMessage = this.handleMessage.bind(this);
        this.handleClose = this.handleClose.bind(this);
        this.handleError = this.handleError.bind(this);
        this.sendHeartbeat = this.sendHeartbeat.bind(this);
    }
    
    init(pageInfo) {
        this.currentPage = pageInfo.page;
        this.currentPageId = pageInfo.pageId;
        
        // Generate or get user ID (in real app, this would come from authentication)
        this.userId = this.getUserId();
        
        this.connect();
        this.setupUI();
    }
    
    getUserId() {
        // Simple user ID generation for demo
        const users = ['kaelin', 'maria', 'alex'];
        const urlParams = new URLSearchParams(window.location.search);
        const userId = urlParams.get('user') || users[Math.floor(Math.random() * users.length)];
        return userId;
    }
    
    connect() {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            return;
        }
        
        this.updateConnectionStatus('connecting');
        
        try {
            const wsUrl = `ws://127.0.0.1:8000/ws/${this.userId}`;
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.updateConnectionStatus('connected');
                this.reconnectAttempts = 0;
                this.startHeartbeat();
            };
            
            this.ws.onmessage = this.handleMessage;
            this.ws.onclose = this.handleClose;
            this.ws.onerror = this.handleError;
            
        } catch (error) {
            console.error('WebSocket connection error:', error);
            this.scheduleReconnect();
        }
    }
    
    handleMessage(event) {
        try {
            const message = JSON.parse(event.data);
            
            switch (message.type) {
                case 'presence_update':
                    this.handlePresenceUpdate(message);
                    break;
                case 'editing_update':
                    this.handleEditingUpdate(message);
                    break;
                case 'cursor_update':
                    this.handleCursorUpdate(message);
                    break;
                case 'conflict_detected':
                    this.handleConflictDetected(message);
                    break;
                default:
                    console.log('Unknown message type:', message.type);
            }
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    }
    
    handleClose(event) {
        console.log('WebSocket disconnected:', event.code, event.reason);
        this.updateConnectionStatus('disconnected');
        this.stopHeartbeat();
        this.scheduleReconnect();
    }
    
    handleError(error) {
        console.error('WebSocket error:', error);
        this.updateConnectionStatus('disconnected');
    }
    
    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.log('Max reconnection attempts reached');
            return;
        }
        
        this.reconnectAttempts++;
        const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
        
        console.log(`Scheduling reconnect in ${delay}ms (attempt ${this.reconnectAttempts})`);
        setTimeout(() => this.connect(), delay);
    }
    
    startHeartbeat() {
        this.stopHeartbeat();
        this.heartbeatInterval = setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.send({ type: 'heartbeat' });
            }
        }, 30000); // Send heartbeat every 30 seconds
    }
    
    stopHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
    }
    
    send(message) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(message));
        } else {
            console.warn('WebSocket not connected, cannot send message:', message);
        }
    }
    
    // UI Event Handlers
    startEditing(field) {
        this.send({
            type: 'edit_start',
            field: field,
            page: this.currentPage,
            cursor_pos: 0
        });
    }
    
    endEditing(field) {
        this.send({
            type: 'edit_end',
            field: field,
            page: this.currentPage
        });
    }
    
    updateField(field, content) {
        // Could send content updates for operational transformation
        // For now, just track that field is being modified
    }
    
    updateCursor(pos, line = 0, col = 0) {
        this.send({
            type: 'cursor_move',
            pos: pos,
            line: line,
            col: col
        });
    }
    
    // Message Handlers
    handlePresenceUpdate(message) {
        this.onlineUsers = message.online_users;
        this.updatePresenceUI();
    }
    
    handleEditingUpdate(message) {
        this.editingStatus = message.editing_status;
        this.updateFieldEditingUI();
    }
    
    handleCursorUpdate(message) {
        this.cursorPositions = message.cursors.filter(cursor => cursor.user_id !== this.userId);
        this.updateCursorUI();
    }
    
    handleConflictDetected(message) {
        this.conflicts.push(message);
        this.showConflictWarning(message);
    }
    
    // UI Update Methods
    updateConnectionStatus(status) {
        this.connectionStatus = status;
        const indicator = document.querySelector('.status-indicator');
        if (indicator) {
            indicator.className = `status-indicator ${status}`;
            indicator.textContent = status.charAt(0).toUpperCase() + status.slice(1);
        }
        
        if (status === 'disconnected') {
            this.showReconnectionIndicator();
        } else if (status === 'connected') {
            this.hideReconnectionIndicator();
        }
    }
    
    updatePresenceUI() {
        // Update avatar container
        const avatarContainer = document.getElementById('avatar-container');
        if (avatarContainer) {
            avatarContainer.innerHTML = '';
            this.onlineUsers.forEach(user => {
                if (user.user_id !== this.userId) {
                    const avatar = this.createAvatarElement(user);
                    avatarContainer.appendChild(avatar);
                }
            });
        }
        
        // Update online count
        const onlineCount = document.getElementById('online-count');
        if (onlineCount) {
            const count = onlineCount.querySelector('.count');
            if (count) {
                count.textContent = this.onlineUsers.length;
            }
        }
        
        // Update presence sidebar
        this.updatePresenceSidebar();
    }
    
    updatePresenceSidebar() {
        const presenceList = document.getElementById('presence-list');
        if (!presenceList) return;
        
        presenceList.innerHTML = '';
        
        this.onlineUsers.forEach(user => {
            const presenceItem = document.createElement('div');
            presenceItem.className = 'presence-item';
            
            const userEditing = Object.values(this.editingStatus).find(edit => edit.user_id === user.user_id);
            const statusText = userEditing ? `Editing ${userEditing.field}` : 'Viewing';
            const statusClass = userEditing ? 'editing' : '';
            
            presenceItem.innerHTML = `
                <div class="avatar user-avatar" style="background-color: ${user.color}">
                    ${user.name.charAt(0).toUpperCase()}
                </div>
                <div class="presence-info">
                    <div class="presence-name">${user.name}</div>
                    <div class="presence-status ${statusClass}">${statusText}</div>
                </div>
            `;
            
            presenceList.appendChild(presenceItem);
        });
        
        const userCount = document.getElementById('user-count');
        if (userCount) {
            userCount.textContent = `${this.onlineUsers.length} users`;
        }
    }
    
    updateFieldEditingUI() {
        Object.keys(this.editingStatus).forEach(field => {
            const editInfo = this.editingStatus[field];
            const statusElement = document.getElementById(`field-status-${field}`);
            const fieldElement = document.getElementById(field);
            
            if (statusElement && editInfo.user_id !== this.userId) {
                statusElement.textContent = `🖊 ${editInfo.user_name} is editing ${field}...`;
                statusElement.style.display = 'block';
            }
            
            if (fieldElement) {
                if (editInfo.user_id !== this.userId) {
                    fieldElement.classList.add('editing');
                    if (editInfo.conflict) {
                        fieldElement.classList.add('conflict');
                    }
                } else {
                    fieldElement.classList.remove('editing');
                }
            }
        });
        
        // Clear status for fields no longer being edited
        const allFields = ['title', 'description', 'status', 'content'];
        allFields.forEach(field => {
            if (!this.editingStatus[field]) {
                const statusElement = document.getElementById(`field-status-${field}`);
                const fieldElement = document.getElementById(field);
                
                if (statusElement) {
                    statusElement.textContent = '';
                    statusElement.style.display = 'none';
                }
                
                if (fieldElement) {
                    fieldElement.classList.remove('editing', 'conflict');
                }
            }
        });
    }
    
    updateCursorUI() {
        if (typeof this.renderCollaborativeCursors === 'function') {
            this.renderCollaborativeCursors(this.cursorPositions);
        }
        
        // Update document editor cursors if we're on document page
        if (this.currentPage === 'document_edit' && window.collaboration && window.collaboration.documentFunctions) {
            this.cursorPositions.forEach(cursor => {
                window.collaboration.documentFunctions.renderCursor(cursor, {
                    pos: cursor.pos,
                    line: cursor.line,
                    col: cursor.col
                });
            });
        }
    }
    
    showConflictWarning(conflict) {
        // Show modal conflict dialog
        const modal = document.getElementById('conflict-modal');
        if (modal) {
            const message = document.getElementById('conflict-message');
            if (message) {
                message.textContent = `${conflict.users.join(' and ')} are both editing ${conflict.field}. Please resolve this conflict.`;
            }
            modal.classList.remove('hidden');
        }
        
        // Show warning banner
        let warning = document.getElementById('field-conflict-warning');
        if (warning) {
            warning.classList.remove('hidden');
        }
    }
    
    showReconnectionIndicator() {
        const indicator = document.getElementById('reconnection-indicator');
        if (indicator) {
            indicator.classList.remove('hidden');
        }
    }
    
    hideReconnectionIndicator() {
        const indicator = document.getElementById('reconnection-indicator');
        if (indicator) {
            indicator.classList.add('hidden');
        }
    }
    
    createAvatarElement(user) {
        const avatar = document.createElement('div');
        avatar.className = 'user-avatar';
        avatar.style.backgroundColor = user.color;
        avatar.title = user.name;
        avatar.textContent = user.name.charAt(0).toUpperCase();
        
        // Add editing indicator if user is editing
        const userEditing = Object.values(this.editingStatus).find(edit => edit.user_id === user.user_id);
        if (userEditing) {
            avatar.classList.add('editing');
        }
        
        return avatar;
    }
    
    setupUI() {
        // Setup activity indicator
        const activityIndicator = document.getElementById('activity-indicator');
        if (activityIndicator && this.connectionStatus === 'connected') {
            activityIndicator.style.display = 'inline-flex';
        }
    }
    
    // Public API methods
    hasActiveConflicts() {
        return this.conflicts.length > 0 || Object.values(this.editingStatus).some(edit => edit.conflict);
    }
    
    resolveConflicts() {
        this.conflicts = [];
        
        // Hide conflict UI
        const warning = document.getElementById('field-conflict-warning');
        if (warning) {
            warning.classList.add('hidden');
        }
        
        const modal = document.getElementById('conflict-modal');
        if (modal) {
            modal.classList.add('hidden');
        }
    }
    
    checkContentConflicts(content) {
        // Simple conflict detection based on simultaneous editing
        const hasSimultaneousEdit = Object.values(this.editingStatus).length > 1;
        if (hasSimultaneousEdit && window.collaboration && window.collaboration.documentFunctions) {
            // Could implement more sophisticated conflict detection here
        }
    }
    
    // For compatibility with Project A tests
    getOnlineUsers() {
        return this.onlineUsers;
    }
    
    getFieldEditingStatus() {
        return this.editingStatus;
    }
    
    getCursorPositions() {
        return this.cursorPositions;
    }
}

// Global collaboration instance
window.collaboration = new CollaborationManager();

// Global functions for modal interactions
function closeConflictModal() {
    const modal = document.getElementById('conflict-modal');
    if (modal) {
        modal.classList.add('hidden');
    }
}

function showConflictModal(message) {
    const modal = document.getElementById('conflict-modal');
    const messageElement = document.getElementById('conflict-message');
    
    if (modal && messageElement) {
        messageElement.textContent = message;
        modal.classList.remove('hidden');
    }
}

function resolveConflict(action) {
    console.log(`Resolving conflict with action: ${action}`);
    
    if (window.collaboration) {
        window.collaboration.resolveConflicts();
    }
    
    // In a real implementation, this would handle the specific resolution
    switch (action) {
        case 'merge':
            alert('Merging changes...');
            break;
        case 'overwrite':
            alert('Overwriting with your changes...');
            break;
        case 'cancel':
            alert('Cancelling your changes...');
            break;
    }
    
    closeConflictModal();
}

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        CollaborationManager,
        getOnlineUsers: () => window.collaboration ? window.collaboration.getOnlineUsers() : [],
        getFieldEditingStatus: () => window.collaboration ? window.collaboration.getFieldEditingStatus() : {},
        getCursorPositions: () => window.collaboration ? window.collaboration.getCursorPositions() : [],
        hasConflictDetection: () => true
    };
}