class SSENotificationManager {
    constructor() {
        this.eventSource = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 5000;
        this.notificationSound = null;
        this.keepAliveInterval = null;
        
        this.init();
    }
    
    init() {
        this.loadNotificationSound();
        this.setupEventListeners();
        this.connectSSE();
    }
    
    loadNotificationSound() {
        // Base64 encoded notification sound
        this.notificationSound = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmIdBSuDy/LWfywGKILM8+KAQF+a2/LGdiMFl2+z09eUVAjOhsnzu4IxBAIAAAI=');
    }
    
    connectSSE() {
        if (this.eventSource && this.eventSource.readyState !== EventSource.CLOSED) {
            return;
        }
        
        try {
            this.eventSource = new EventSource('/interactions/sse/stream/');
            
            this.eventSource.onopen = () => {
                // console.log('✅ SSE Connected');
                this.reconnectAttempts = 0;
                this.hideConnectionStatus();
                this.startKeepAlive();
            };
            
            this.eventSource.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleNotification(data);
                } catch (error) {
                    // console.error('Error parsing SSE data:', error);
                }
            };
            
            this.eventSource.onerror = (error) => {
                // console.error('❌ SSE Error:', error);
                // this.showConnectionStatus(gettext('Mất kết nối, đang thử kết nối lại...'));
                this.stopKeepAlive();
                this.handleReconnection();
            };
            
        } catch (error) {
            // console.error('Failed to create SSE connection:', error);
            this.handleReconnection();
        }
    }
    
    startKeepAlive() {
        // Send a keep-alive ping every 30 seconds to maintain connection
        this.keepAliveInterval = setInterval(() => {
            if (this.eventSource && this.eventSource.readyState === EventSource.OPEN) {
                // Send a lightweight request to keep connection alive
                fetch('/interactions/sse/ping/', {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': this.getCSRFToken(),
                    }
                }).catch(() => {
                    // If ping fails, connection might be lost
                    if (this.eventSource.readyState === EventSource.CLOSED) {
                        this.handleReconnection();
                    }
                });
            }
        }, 30000);
    }
    
    stopKeepAlive() {
        if (this.keepAliveInterval) {
            clearInterval(this.keepAliveInterval);
            this.keepAliveInterval = null;
        }
    }
    
    handleReconnection() {
        if (this.eventSource) {
            this.eventSource.close();
            this.eventSource = null;
        }
        
        this.stopKeepAlive();
        
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            const delay = this.reconnectDelay * Math.pow(1.5, this.reconnectAttempts - 1);
            
            // console.log(🔄 Reconnecting in ${delay/1000}s (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts}));
            
            setTimeout(() => {
                this.connectSSE();
            }, delay);
        } else {
            // console.error('❌ Max reconnection attempts reached');
            // this.showConnectionStatus(gettext('Không thể kết nối. Vui lòng tải lại trang.'), 'error');
        }
    }
    
    handleNotification(data) {
        if (data.type === 'notification') {
            // Show popup notification
            this.showPopupNotification(data.data);
            
            // Add to notification list (tích hợp với NotificationListManager)
            if (window.notificationListManager) {
                window.notificationListManager.prependNotification(data.data);
                window.notificationListManager.updateNotificationBadge(1);
            }
            
            // Play sound
            // this.playNotificationSound();
        }
    }
    
    showPopupNotification(notification) {
        // Remove existing popup notifications to avoid overlap
        const existingPopups = document.querySelectorAll('.notification-popup');
        existingPopups.forEach(popup => popup.remove());
        
        // Get appropriate icon based on notification type
        let iconClass = 'bx bx-bell';
        let iconColor = '#4a7c59';
        switch(notification.notification_type) {
            case 'MENTION':
                iconClass = 'bx bx-at';
                iconColor = '#17a2b8';
                break;
            case 'COMMENT':
                iconClass = 'bx bx-message';
                iconColor = '#0d6efd';
                break;
            case 'REPLY':
                iconClass = 'bx bx-reply';
                iconColor = '#198754';
                break;
            case 'REVIEW':
                iconClass = 'bx bx-star';
                iconColor = '#ffc107';
                break;
            case 'LIKE':
                iconClass = 'bx bx-heart';
                iconColor = '#dc3545';
                break;
            case 'REPORT':
                iconClass = 'bx bx-flag';
                iconColor = '#fd7e14';
                break;
            case 'SYSTEM':
                iconClass = 'bx bx-cog';
                iconColor = '#6c757d';
                break;
            case 'EDIT':
                iconClass = 'bx bx-edit';
                iconColor = '#17a2b8';
                break;
            case 'DELETE':
                iconClass = 'bx bx-trash';
                iconColor = '#dc3545';
                break;
            case 'UPDATE':
                iconClass = 'bx bx-refresh';
                iconColor = '#198754';
                break;
        }
        
        // Create popup notification
        const popup = document.createElement('div');
        popup.className = 'notification-popup';
        popup.style.cssText = `
            position: fixed; 
            top: 80px; 
            right: 20px; 
            z-index: 9999;
            background: linear-gradient(135deg, #e8f5e8 0%, #f0fff0 100%);
            color: #2d5016; 
            padding: 16px 20px;
            border-radius: 12px; 
            max-width: 380px; 
            min-width: 280px;
            box-shadow: 0 8px 32px rgba(45, 80, 22, 0.15);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(144, 238, 144, 0.3);
            animation: slideInRight 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            cursor: pointer;
            transition: all 0.3s ease;
        `;
        
        popup.innerHTML = `
            <div style="display: flex; align-items: start; gap: 12px;">
                <div style="
                    background: rgba(144, 238, 144, 0.3); 
                    border-radius: 50%; 
                    padding: 8px; 
                    flex-shrink: 0;
                ">
                    <i class="${iconClass}" style="font-size: 18px; color: ${iconColor};"></i>
                </div>
                <div style="flex-grow: 1; min-width: 0;">
                    <div style="
                        font-weight: 600; 
                        margin-bottom: 6px; 
                        font-size: 15px;
                        line-height: 1.3;
                        color: #2d5016;
                    ">${this.escapeHtml(notification.title)}</div>
                    <div style="
                        font-size: 13px; 
                        line-height: 1.4; 
                        opacity: 0.8;
                        color: #4a7c59;
                        word-wrap: break-word;
                    ">${this.escapeHtml(notification.content)}</div>
                    <div style="
                        font-size: 11px; 
                        opacity: 0.6; 
                        margin-top: 6px;
                        display: flex;
                        align-items: center;
                        gap: 4px;
                        color: #6b8e23;
                    ">
                        <i class="bx bx-time"></i>
                        ${gettext("Vừa xong")}
                    </div>
                </div>
                <button class="popup-close-btn" style="
                    background: rgba(144, 238, 144, 0.2); 
                    border: none; 
                    color: #4a7c59;
                    cursor: pointer; 
                    font-size: 16px;
                    border-radius: 50%;
                    width: 28px;
                    height: 28px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    flex-shrink: 0;
                    transition: all 0.2s ease;
                " onmouseover="this.style.background='rgba(144, 238, 144, 0.4)'" 
                onmouseout="this.style.background='rgba(144, 238, 144, 0.2)'">×</button>
            </div>
        `;
        
        // Add hover effects
        popup.addEventListener('mouseenter', () => {
            popup.style.transform = 'translateY(-2px)';
            popup.style.boxShadow = '0 12px 40px rgba(45, 80, 22, 0.2)';
        });
        
        popup.addEventListener('mouseleave', () => {
            popup.style.transform = 'translateY(0)';
            popup.style.boxShadow = '0 8px 32px rgba(45, 80, 22, 0.15)';
        });
        
        // Close button event
        const closeBtn = popup.querySelector('.popup-close-btn');
        closeBtn.addEventListener('click', (e) => {
            e.stopPropagation(); // Prevent popup click event
            popup.remove();
        });
        
        // Main popup click event - mark as read and redirect
        popup.addEventListener('click', (e) => {
            // Don't trigger if clicking close button
            if (e.target.classList.contains('popup-close-btn')) {
                return;
            }
            
            // Mark notification as read if it exists in the notification list
            if (window.notificationListManager && notification.id) {
                const notificationItem = document.querySelector(`[data-notification-id="${notification.id}"]`);
                if (notificationItem && notificationItem.classList.contains('unread')) {
                    // Mark as read optimistically
                    notificationItem.classList.remove('unread');
                    const unreadIndicator = notificationItem.querySelector('.unread-indicator');
                    if (unreadIndicator) {
                        unreadIndicator.remove();
                    }
                    window.notificationListManager.updateNotificationBadge(-1);
                    
                    // Send request to server
                    window.notificationListManager.markNotificationAsRead(notification.id, notificationItem, false);
                }
            }
            
            // Handle redirect
            if (notification.redirect_url && notification.redirect_url !== '#') {
                const currentUrl = window.location.href;
                const targetUrl = new URL(notification.redirect_url, window.location.origin).href;
                
                // Compare current URL with target URL
                if (currentUrl === targetUrl) {
                    // If URLs are the same, reload page to update content
                    window.location.reload();
                } else {
                    // If URLs are different, navigate normally
                    window.location.href = notification.redirect_url;
                }
            }
            
            // Remove popup after click
            popup.remove();
        });
        
        document.body.appendChild(popup);
        
        // Auto remove after 8 seconds
        const autoRemoveTimeout = setTimeout(() => {
            if (popup.parentNode) {
                popup.style.animation = 'slideOutRight 0.4s cubic-bezier(0.4, 0, 0.2, 1)';
                setTimeout(() => popup.remove(), 400);
            }
        }, 8000);
        
        // Clear timeout if popup is manually removed
        popup.addEventListener('remove', () => {
            clearTimeout(autoRemoveTimeout);
        });
    }
    
    // playNotificationSound() {
    //     try {
    //         if (this.notificationSound) {
    //             this.notificationSound.currentTime = 0;
    //             this.notificationSound.volume = 0.3;
    //             this.notificationSound.play().catch(e => {
    //                 console.log('Could not play notification sound:', e);
    //             });
    //         }
    //     } catch (error) {
    //         console.log('Notification sound error:', error);
    //     }
    // }
    
    showConnectionStatus(message, type = 'warning') {
        let statusBar = document.getElementById('connection-status');
        
        if (!statusBar) {
            statusBar = document.createElement('div');
            statusBar.id = 'connection-status';
            statusBar.style.cssText = `
                position: fixed; 
                top: 0; 
                left: 0; 
                right: 0; 
                z-index: 10000;
                padding: 8px 16px;
                text-align: center;
                font-size: 13px;
                font-weight: 500;
                color: white;
                background: ${type === 'error' ? '#dc3545' : '#ffc107'};
                animation: slideDownStatus 0.3s ease-out;
            `;
            document.body.appendChild(statusBar);
        }
        
        statusBar.textContent = message;
        statusBar.style.display = 'block';
    }
    
    hideConnectionStatus() {
        const statusBar = document.getElementById('connection-status');
        if (statusBar) {
            statusBar.style.animation = 'slideUpStatus 0.3s ease-in';
            setTimeout(() => {
                if (statusBar.parentNode) {
                    statusBar.remove();
                }
            }, 300);
        }
    }
    
    setupEventListeners() {
        // Enhanced visibility change handler - only reconnect if truly disconnected
        document.addEventListener('visibilitychange', () => {
            if (document.visibilityState === 'visible') {
                // Only reconnect if connection is actually closed/failed
                if (!this.eventSource || this.eventSource.readyState === EventSource.CLOSED) {
                    console.log('Page became visible, reconnecting SSE...');
                    this.connectSSE();
                }
            }
            // Remove the disconnect logic when page becomes hidden
            // This allows SSE to continue running in background tabs
        });
        
        // Enhanced beforeunload handler
        window.addEventListener('beforeunload', () => {
            this.disconnect();
        });
        
        // Handle online/offline events
        window.addEventListener('online', () => {
            if (!this.eventSource || this.eventSource.readyState === EventSource.CLOSED) {
                console.log('Connection restored, reconnecting SSE...');
                this.connectSSE();
            }
        });
        
        // Optional: Handle focus/blur for additional reliability
        window.addEventListener('focus', () => {
            // Check connection health when window gets focus
            if (this.eventSource && this.eventSource.readyState === EventSource.CONNECTING) {
                // If stuck in connecting state, force reconnect
                setTimeout(() => {
                    if (this.eventSource && this.eventSource.readyState === EventSource.CONNECTING) {
                        this.handleReconnection();
                    }
                }, 5000);
            }
        });
    }
    
    disconnect() {
        this.stopKeepAlive();
        if (this.eventSource) {
            this.eventSource.close();
            this.eventSource = null;
            // console.log('🔌 SSE Disconnected');
        }
    }
    
    getCSRFToken() {
        const meta = document.querySelector('meta[name="csrf-token"]');
        if (meta) {
            return meta.getAttribute('content');
        }
        
        const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
        return csrfInput ? csrfInput.value : '';
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Enhanced Notification List Manager with Offset-based Pagination
class NotificationListManager {
    constructor() {
        this.offset = 0;
        this.loading = false;
        this.hasMore = true;
        
        this.notificationList = document.getElementById('notificationList');
        this.loadingIndicator = document.getElementById('loadingIndicator');
        this.notificationBtn = document.getElementById('notificationBtn');
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Scroll event for loading more notifications
        if (this.notificationList) {
            this.notificationList.addEventListener('scroll', () => {
                if (this.loading || !this.hasMore) return;
                
                const scrollTop = this.notificationList.scrollTop;
                const scrollHeight = this.notificationList.scrollHeight;
                const clientHeight = this.notificationList.clientHeight;
                
                // Load more when scrolled to bottom (with 10px threshold)
                if (scrollTop + clientHeight >= scrollHeight - 10) {
                    this.loadMoreNotifications();
                }
            });
        }
        
        if (this.notificationList) {
            this.notificationList.addEventListener('click', (e) => {
                const notificationItem = e.target.closest('.notification-item');
                if (notificationItem) {
                    const notificationId = notificationItem.dataset.notificationId;
                    const redirectUrl = notificationItem.dataset.redirectUrl;
                    const isUnread = notificationItem.classList.contains('unread');
                    
                    // Luôn luôn mark as read trước khi xử lý redirect
                    if (isUnread) {
                        // Mark as read ngay lập tức (optimistic update)
                        notificationItem.classList.remove('unread');
                        const unreadIndicator = notificationItem.querySelector('.unread-indicator');
                        if (unreadIndicator) {
                            unreadIndicator.remove();
                        }
                        this.updateNotificationBadge(-1);
                        
                        // Gửi request để mark as read trên server
                        this.markNotificationAsRead(notificationId, notificationItem, false); // false = đã update UI rồi
                    }
                    
                    // Xử lý redirect
                    if (redirectUrl && redirectUrl !== '#') {
                        const currentUrl = window.location.href;
                        const targetUrl = new URL(redirectUrl, window.location.origin).href;
                        
                        // So sánh URL hiện tại với URL đích
                        if (currentUrl === targetUrl) {
                            // Nếu URL giống nhau, reload trang để cập nhật nội dung
                            window.location.reload();
                        } else {
                            // Nếu URL khác nhau, chuyển hướng bình thường
                            window.location.href = redirectUrl;
                        }
                    }
                }
            });
        }

        // Sửa phần event listener cho notification button
        if (this.notificationBtn) {
            this.notificationBtn.addEventListener('click', (e) => {
                // Chỉ cuộn notification list về đầu, không cuộn trang
                if (this.notificationList) {
                    this.notificationList.scrollTop = 0;
                }
                
                // Không gọi window.scrollTo() nữa để tránh cuộn trang
            });
        }
        
        // Event listener cho dropdown show
        const notificationDropdown = document.querySelector('.notification-menu');
        if (notificationDropdown) {
            notificationDropdown.addEventListener('show.bs.dropdown', () => {
                // Reset scroll position khi mở dropdown
                if (this.notificationList) {
                    this.notificationList.scrollTop = 0;
                }
            });
        }
    }
    
    loadMoreNotifications() {
        if (this.loading || !this.hasMore) return;
        
        this.loading = true;
        this.loadingIndicator.classList.remove('d-none');
        
        fetch(`/interactions/ajax/notifications/load_more/?offset=${this.offset}`, {
            method: 'GET',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': this.getCSRFToken(),
            }
        })
        .then(response => response.json())
        .then(data => {
            console.log(data);
            if (data.success && data.notifications.length > 0) {
                this.offset += data.notifications.length;
                this.appendNotifications(data.notifications);
                this.hasMore = data.has_more;
            } else {
                this.hasMore = false;
            }
        })
        .catch(error => {
            // console.error('Error loading more notifications:', error);
        })
        .finally(() => {
            this.loading = false;
            this.loadingIndicator.classList.add('d-none');
        });
    }
    
    appendNotifications(notifications) {
        notifications.forEach(notification => {
            const notificationHtml = this.createNotificationHTML(notification);
            this.notificationList.insertAdjacentHTML('beforeend', notificationHtml);
        });
    }
    
    // Method để prepend notification mới từ SSE
    prependNotification(notification) {
        if (!this.notificationList) return;
        
        // Check if "no notifications" message exists and remove it
        const emptyMessage = this.notificationList.querySelector('.dropdown-item-text');
        if (emptyMessage) {
            emptyMessage.remove();
        }
        
        // Create notification HTML and prepend to list
        const notificationHtml = this.createNotificationHTML({
            ...notification,
            is_read: false,
            created_at: gettext('Vừa xong')
        });
        
        this.notificationList.insertAdjacentHTML('afterbegin', notificationHtml);
        
        // Tăng offset để đồng bộ với việc thêm thông báo mới
        this.offset++;
        
        // Add animation to new notification
        const newItem = this.notificationList.firstElementChild;
        if (newItem) {
            newItem.style.animation = 'slideInDown 0.4s ease-out';
            newItem.style.background = 'rgba(13, 110, 253, 0.1)';
            
            // Remove animation and highlight after delay
            setTimeout(() => {
                newItem.style.animation = '';
                newItem.style.background = '';
            }, 2000);
        }
        
        // Limit to 50 notifications max in DOM for performance
        const items = this.notificationList.querySelectorAll('.notification-item');
        if (items.length > 50) {
            items[items.length - 1].remove();
            // Giảm offset để đồng bộ với việc xóa thông báo cuối
            this.offset--;
        }
    }
    
    createNotificationHTML(notification) {
        const unreadClass = notification.is_read ? '' : 'unread';
        const unreadIndicator = notification.is_read ? '' : `
            <div class="unread-indicator">
                <span class="badge bg-primary rounded-pill">&nbsp;</span>
            </div>
        `;
        
        // Get appropriate icon based on notification type
        let iconClass = 'bx bx-info-circle text-primary';
        switch(notification.notification_type) {
            case 'MENTION':
                iconClass = 'bx bx-at text-info';
                break;
            case 'COMMENT':
                iconClass = 'bx bx-message text-primary';
                break;
            case 'REPLY':
                iconClass = 'bx bx-reply text-success';
                break;
            case 'REVIEW':
                iconClass = 'bx bx-star text-warning';
                break;
            case 'LIKE':
                iconClass = 'bx bx-heart text-danger';
                break;
            case 'REPORT':
                iconClass = 'bx bx-flag text-warning';
                break;
            case 'SYSTEM':
                iconClass = 'bx bx-cog text-secondary';
                break;
            case 'EDIT':
                iconClass = 'bx bx-edit text-info';
                break;
            case 'DELETE':
                iconClass = 'bx bx-trash text-danger';
                break;
            case 'UPDATE':
                iconClass = 'bx bx-refresh text-success';
                break;
        }
        
        return `
            <div class="dropdown-item notification-item ${unreadClass}" 
                data-notification-id="${notification.id}"
                data-redirect-url="${notification.redirect_url || '#'}">
                <div class="d-flex align-items-start">
                    <div class="notification-icon me-2">
                        <i class="${iconClass}"></i>
                    </div>
                    <div class="notification-content flex-grow-1">
                        <div class="notification-title fw-bold">${this.escapeHtml(notification.title)}</div>
                        <div class="notification-message text-muted small">${this.escapeHtml(notification.content)}</div>
                        <div class="notification-time text-muted small">
                            <i class="bx bx-time"></i>
                            ${notification.created_at}
                        </div>
                    </div>
                    ${unreadIndicator}
                </div>
            </div>
        `;
    }
    
    markNotificationAsRead(notificationId, notificationElement, shouldUpdateUI = true) {
        const wasUnread = notificationElement.classList.contains('unread');
        
        fetch(`/interactions/ajax/notifications/${notificationId}/mark_read/`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': this.getCSRFToken(),
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success && shouldUpdateUI) {
                // Chỉ update UI nếu shouldUpdateUI = true
                notificationElement.classList.remove('unread');
                const unreadIndicator = notificationElement.querySelector('.unread-indicator');
                if (unreadIndicator) {
                    unreadIndicator.remove();
                }
                
                // Chỉ update badge count nếu thông báo trước đó là unread
                if (wasUnread) {
                    this.updateNotificationBadge(-1);
                }
            }
        })
        .catch(error => {
            console.error('Error marking notification as read:', error);
            
            // Nếu có lỗi và đã update UI trước đó, revert lại
            if (!shouldUpdateUI && wasUnread) {
                notificationElement.classList.add('unread');
                // Thêm lại unread indicator nếu cần
                const unreadIndicator = document.createElement('div');
                unreadIndicator.className = 'unread-indicator';
                unreadIndicator.innerHTML = '<span class="badge bg-primary rounded-pill">&nbsp;</span>';
                notificationElement.querySelector('.d-flex').appendChild(unreadIndicator);
                this.updateNotificationBadge(1);
            }
        });
    }
    
    updateNotificationBadge(change) {
        const badge = this.notificationBtn ? this.notificationBtn.querySelector('.badge') : null;
        
        if (change > 0) {
            // Tăng counter
            if (badge) {
                const currentCount = parseInt(badge.textContent) || 0;
                const newCount = currentCount + change;
                badge.textContent = newCount;
                
                // Add animation
                badge.style.animation = 'pulse 0.6s ease-in-out';
                setTimeout(() => {
                    badge.style.animation = '';
                }, 600);
            } else if (this.notificationBtn) {
                // Tạo badge mới nếu chưa có
                const newBadge = document.createElement('span');
                newBadge.className = 'badge bg-danger rounded-pill ms-1';
                newBadge.textContent = change;
                newBadge.style.animation = 'pulse 0.6s ease-in-out';
                this.notificationBtn.appendChild(newBadge);
                
                setTimeout(() => {
                    newBadge.style.animation = '';
                }, 600);
            }
        } else if (change < 0 && badge) {
            // Giảm counter
            const currentCount = parseInt(badge.textContent) || 0;
            const newCount = Math.max(0, currentCount + change);
            
            if (newCount === 0) {
                badge.remove();
            } else {
                badge.textContent = newCount;
            }
        }
        
        // Update header count in dropdown
        this.updateHeaderCount(change);
    }
    
    updateHeaderCount(change) {
        const headerCount = document.querySelector('.notification-menu .dropdown-header small');
        if (headerCount && change !== 0) {
            const text = headerCount.textContent;
            const currentCount = parseInt(text) || 0;
            const newCount = Math.max(0, currentCount + change);
            
            if (newCount === 0) {
                headerCount.textContent = '';
                headerCount.style.display = 'none';
            } else {
                headerCount.textContent = newCount + " " + gettext('chưa đọc');
                headerCount.style.display = 'inline';
            }
        }
    }
    
    getCSRFToken() {
        const meta = document.querySelector('meta[name="csrf-token"]');
        if (meta) {
            return meta.getAttribute('content');
        }
        
        const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
        return csrfInput ? csrfInput.value : '';
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Add required CSS animations
const notificationStyles = document.createElement('style');
notificationStyles.textContent = `
    @keyframes slideInRight {
        from { 
            transform: translateX(100%); 
            opacity: 0; 
        }
        to { 
            transform: translateX(0); 
            opacity: 1; 
        }
    }
    
    @keyframes slideOutRight {
        from { 
            transform: translateX(0); 
            opacity: 1; 
        }
        to { 
            transform: translateX(100%); 
            opacity: 0; 
        }
    }
    
    @keyframes slideDownStatus {
        from { 
            transform: translateY(-100%); 
            opacity: 0; 
        }
        to { 
            transform: translateY(0); 
            opacity: 1; 
        }
    }
    
    @keyframes slideUpStatus {
        from { 
            transform: translateY(0); 
            opacity: 1; 
        }
        to { 
            transform: translateY(-100%); 
            opacity: 0; 
        }
    }
    
    @keyframes slideInDown {
        from { 
            transform: translateY(-20px); 
            opacity: 0; 
        }
        to { 
            transform: translateY(0); 
            opacity: 1; 
        }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.1); }
    }
    
    .notification-popup:hover {
        transform: translateY(-2px);
    }
    
    .notification-item {
        transition: all 0.2s ease;
    }
    
    .notification-item:hover {
        background-color: rgba(0,0,0,0.05) !important;
    }
    
    .notification-item.unread {
        background-color: rgba(13, 110, 253, 0.05);
        border-left: 3px solid #0d6efd;
    }
`;
document.head.appendChild(notificationStyles);

// Initialize managers when DOM is ready
let sseNotificationManager;
let notificationListManager;

function initializeManagers() {
    // Initialize notification list manager first
    notificationListManager = new NotificationListManager();
    
    // Make it globally accessible for SSE manager
    window.notificationListManager = notificationListManager;
    
    // Initialize SSE manager
    sseNotificationManager = new SSENotificationManager();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeManagers);
} else {
    initializeManagers();
}

