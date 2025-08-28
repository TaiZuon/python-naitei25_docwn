/**
 * Comment Collapse/Expand functionality
 * Handles hiding and showing deeply nested comment replies
 */

class CommentCollapse {
    constructor() {
        this.init();
    }

    init() {
        console.log('CommentCollapse initialized');
        this.bindEvents();
        this.setInitialState();
    }

    setInitialState() {
        // Ensure all collapse buttons have the correct initial state
        $('.collapse-replies-btn').each(function() {
            const $button = $(this);
            const targetId = $button.data('target');
            const $repliesContainer = $(`#${targetId}`);
            
            // Check if replies are hidden (collapsed state)
            if ($repliesContainer.length > 0 && ($repliesContainer.hasClass('collapsed') || $repliesContainer.is(':hidden'))) {
                // Should show "Hiện X trả lời"
                const replyCount = $repliesContainer.find('.comment-item').length;
                $button.data('collapsed', 'true');
                $button.find('i').removeClass('fa-chevron-down').addClass('fa-chevron-up');
                $button.find('.collapse-text').text(`Hiện ${replyCount} trả lời`);
            }
        });
    }

    bindEvents() {
        // Use event delegation to handle dynamically loaded content
        $(document).on('click', '.collapse-replies-btn', (e) => {
            e.preventDefault();
            console.log('Collapse button clicked!', e.currentTarget);
            this.toggleReplies(e.currentTarget);
        });
    }

    toggleReplies(button) {
        const $button = $(button);
        const targetId = $button.data('target');
        const $repliesContainer = $(`#${targetId}`);
        const isCurrentlyCollapsed = $repliesContainer.hasClass('collapsed') || $repliesContainer.is(':hidden');
        
        console.log('Toggle replies:', {
            targetId,
            isCurrentlyCollapsed,
            containerExists: $repliesContainer.length > 0,
            containerVisible: $repliesContainer.is(':visible'),
            hasCollapsedClass: $repliesContainer.hasClass('collapsed')
        });
        
        if (isCurrentlyCollapsed) {
            this.expandReplies($button, $repliesContainer);
        } else {
            this.collapseReplies($button, $repliesContainer);
        }
    }

    collapseReplies($button, $repliesContainer) {
        // Extract the count from the current button text
        const currentText = $button.find('.collapse-text').text();
        const replyCountMatch = currentText.match(/\d+/);
        const replyCount = replyCountMatch ? replyCountMatch[0] : $repliesContainer.find('.comment-item').length;
        
        // Update button state
        $button.data('collapsed', 'true');
        $button.find('i').removeClass('fa-chevron-down').addClass('fa-chevron-up');
        $button.find('.collapse-text').text(`Hiện ${replyCount} trả lời`);
        
        // Collapse with animation
        $repliesContainer.slideUp(300, function() {
            $(this).addClass('collapsed');
        });
    }

    expandReplies($button, $repliesContainer) {
        // Extract the count from the current button text
        const currentText = $button.find('.collapse-text').text();
        const replyCountMatch = currentText.match(/\d+/);
        const replyCount = replyCountMatch ? replyCountMatch[0] : $repliesContainer.find('.comment-item').length;
        
        // Update button state
        $button.data('collapsed', 'false');
        $button.find('i').removeClass('fa-chevron-up').addClass('fa-chevron-down');
        $button.find('.collapse-text').text(`Ẩn ${replyCount} trả lời`);
        
        // Expand with animation
        $repliesContainer.removeClass('collapsed').slideDown(300);
    }

    // Method to reinitialize after AJAX content load
    reinitialize() {
        console.log('CommentCollapse reinitialized after AJAX load');
        this.setInitialState();
    }

    updateReplyCount() {
        // Update reply counts for all collapse buttons
        $('.collapse-replies-btn').each(function() {
            const $button = $(this);
            const currentText = $button.find('.collapse-text').text();
            const replyCountMatch = currentText.match(/\d+/);
            const replyCount = replyCountMatch ? replyCountMatch[0] : 0;
            
            // Update text if not collapsed
            if ($button.data('collapsed') !== 'true') {
                $button.find('.collapse-text').text(`Ẩn ${replyCount} trả lời`);
            } else {
                $button.find('.collapse-text').text(`Hiện ${replyCount} trả lời`);
            }
        });
    }
}

// Initialize when document is ready
$(document).ready(function() {
    window.commentCollapse = new CommentCollapse();
});
