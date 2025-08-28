/* global gettext */

class CommentMentions {
    constructor() {
        this.mentionDropdown = null;
        this.currentTextarea = null;
        this.mentionStartPos = -1;
        this.selectedIndex = -1;
        this.users = [];
        this.init();
    }

    init() {
        this.bindEvents();
        console.log('CommentMentions initialized'); // Debug log
    }

    bindEvents() {
        // Remove existing event handlers to prevent duplicates
        $(document).off('keyup.mentions', 'textarea[name="content"]');
        $(document).off('keydown.mentions', 'textarea[name="content"]');
        $(document).off('click.mentions');
        
        // Handle keyup for mention detection
        $(document).on('keyup.mentions', 'textarea[name="content"]', (e) => {
            this.handleKeyup(e);
        });

        // Handle keydown for navigation
        $(document).on('keydown.mentions', 'textarea[name="content"]', (e) => {
            this.handleKeydown(e);
        });

        // Handle click outside to close dropdown
        $(document).on('click.mentions', (e) => {
            // Don't close if clicking on mention dropdown
            if ($(e.target).closest('.mention-dropdown').length) {
                return;
            }
            // Don't close if clicking on textarea
            if ($(e.target).closest('textarea[name="content"]').length) {
                return;
            }
            this.hideMentionDropdown();
        });
    }

    handleKeyup(e) {
        const textarea = e.target;
        const text = textarea.value;
        const cursorPos = textarea.selectionStart;

        // Find @ symbol before cursor
        const beforeCursor = text.substring(0, cursorPos);
        const mentionMatch = beforeCursor.match(/@(\w*)$/);

        console.log('Keyup event:', { text, cursorPos, beforeCursor, mentionMatch }); // Debug log

        if (mentionMatch) {
            const query = mentionMatch[1];
            this.currentTextarea = textarea;
            this.mentionStartPos = cursorPos - mentionMatch[0].length;
            console.log('Mention detected, searching for:', query); // Debug log
            this.searchUsers(query, textarea);
        } else {
            this.hideMentionDropdown();
        }
    }

    handleKeydown(e) {
        if (!this.mentionDropdown || this.mentionDropdown.hasClass('d-none')) {
            return;
        }

        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                this.selectedIndex = Math.min(this.selectedIndex + 1, this.users.length - 1);
                this.updateSelection();
                break;
            case 'ArrowUp':
                e.preventDefault();
                this.selectedIndex = Math.max(this.selectedIndex - 1, 0);
                this.updateSelection();
                break;
            case 'Enter':
            case 'Tab':
                e.preventDefault();
                this.selectMention(this.selectedIndex);
                break;
            case 'Escape':
                e.preventDefault();
                this.hideMentionDropdown();
                break;
        }
    }

    async searchUsers(query, textarea) {
        try {
            const response = await fetch(`/interactions/ajax/api/search-users/?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            
            console.log('Search response:', data); // Debug log
            
            if (data.success) {
                console.log('Setting this.users to:', data.users); // Debug log
                this.users = data.users;
                this.selectedIndex = 0;
                console.log('this.users after assignment:', this.users); // Debug log
                this.showMentionDropdown(textarea);
            }
        } catch (error) {
            console.error('Error searching users:', error);
        }
    }

    showMentionDropdown(textarea) {
        console.log('showMentionDropdown called with users:', this.users); // Debug log
        
        // Ensure we have the textarea reference
        this.currentTextarea = textarea;
        
        this.hideMentionDropdown();

        if (this.users.length === 0) {
            console.log('No users to show in dropdown'); // Debug log
            return;
        }

        const $textarea = $(textarea);
        const offset = $textarea.offset();
        const lineHeight = parseInt($textarea.css('line-height'));
        
        console.log('Textarea offset:', offset, 'Line height:', lineHeight); // Debug log
        
        // Calculate approximate position
        const top = offset.top + lineHeight + 5;
        const left = offset.left;

        this.mentionDropdown = $(`
            <div class="mention-dropdown">
                ${this.users.map((user, index) => `
                    <div class="mention-item ${index === 0 ? 'active' : ''}" data-index="${index}">
                        <img src="${user.avatar}" alt="${user.username}" class="mention-avatar">
                        <span class="mention-username">${user.username}</span>
                    </div>
                `).join('')}
            </div>
        `);

        this.mentionDropdown.css({
            position: 'absolute',
            top: top,
            left: left
        });

        console.log('Dropdown created, appending to body. Position:', {top, left}); // Debug log

        // Bind click events
        this.mentionDropdown.on('click', '.mention-item', (e) => {
            e.preventDefault();
            e.stopPropagation();
            console.log('Mention item clicked!', e.currentTarget); // Debug log
            const index = parseInt($(e.currentTarget).data('index'));
            console.log('Selecting mention index:', index); // Debug log
            this.selectMention(index);
        });

        // Also bind mousedown to prevent textarea losing focus
        this.mentionDropdown.on('mousedown', '.mention-item', (e) => {
            e.preventDefault();
        });

        $('body').append(this.mentionDropdown);
        
        console.log('Dropdown appended to body. Element:', this.mentionDropdown[0]); // Debug log
    }

    updateSelection() {
        if (!this.mentionDropdown) return;

        this.mentionDropdown.find('.mention-item').removeClass('active');
        this.mentionDropdown.find('.mention-item').eq(this.selectedIndex).addClass('active');
    }

    selectMention(index) {
        console.log('selectMention called with index:', index, 'users:', this.users); // Debug log
        
        if (index < 0 || index >= this.users.length) {
            console.log('Invalid index for selectMention'); // Debug log
            return;
        }

        const user = this.users[index];
        let textarea = this.currentTextarea;
        
        // If textarea is null, try to find the currently focused textarea
        if (!textarea) {
            textarea = document.activeElement;
            if (!textarea || textarea.tagName !== 'TEXTAREA') {
                textarea = document.querySelector('textarea[name="content"]:focus');
            }
            if (!textarea) {
                textarea = document.querySelector('textarea[name="content"]');
            }
            this.currentTextarea = textarea;
        }
        
        console.log('Selected user:', user, 'textarea:', textarea); // Debug log
        
        if (!textarea) {
            console.log('No current textarea found'); // Debug log
            return;
        }
        
        const text = textarea.value;
        const cursorPos = textarea.selectionStart;

        // Replace the @query with @username
        const beforeMention = text.substring(0, this.mentionStartPos);
        const afterCursor = text.substring(cursorPos);
        const newText = beforeMention + `@${user.username} ` + afterCursor;

        console.log('Updating textarea text from:', text, 'to:', newText); // Debug log

        textarea.value = newText;
        const newCursorPos = this.mentionStartPos + user.username.length + 2;
        textarea.setSelectionRange(newCursorPos, newCursorPos);
        textarea.focus();

        this.hideMentionDropdown();
    }

    hideMentionDropdown() {
        if (this.mentionDropdown) {
            this.mentionDropdown.remove();
            this.mentionDropdown = null;
        }
        // Don't reset currentTextarea here - keep it for potential selection
        // this.currentTextarea = null;
        this.mentionStartPos = -1;
        this.selectedIndex = -1;
        // Don't clear users array here - it's needed for showMentionDropdown
        // this.users = [];
    }

    // Static method to highlight mentions in text
    static highlightMentions(text) {
        return text.replace(/@(\w+)/g, '<span class="mention-highlight">@$1</span>');
    }
}

// Initialize when document is ready
$(document).ready(function() {
    window.commentMentions = new CommentMentions();
});
