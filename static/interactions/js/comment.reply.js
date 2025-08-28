/* global gettext */

$(document).ready(function () {
    const $container = $('#comment-container');

    function getCsrfToken($form) {
        return $form.find('[name=csrfmiddlewaretoken]').val() || $('input[name=csrfmiddlewaretoken]').first().val();
    }

    // Submit comment / reply
    $container.on('submit', '.comment-form', function (e) {
        e.preventDefault();
        const $form = $(this);
        const url = $form.attr('action');
        const formData = new FormData(this);
        const csrftoken = getCsrfToken($form);

       if (!csrftoken) {
            alert(gettext("CSRF token missing. Reload the page and try again."));
            return;
        }

        $.ajax({
            url: url,
            method: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            headers: {
                'X-CSRFToken': csrftoken,
                'X-Requested-With': 'XMLHttpRequest'
            },
            success: function (data) {
                if (data.success) {
                    // Replace toàn bộ container comment bằng HTML mới
                    $container.html(data.html);

                    // Reset form
                    $form[0].reset();
                    if ($form.hasClass('reply-form')) $form.addClass('d-none');
                    
                    // Reinitialize mentions functionality after loading new content
                    if (window.commentMentions) {
                        window.commentMentions.init();
                    }
                } else {
                    alert("Có lỗi: " + JSON.stringify(data.errors));
                }
            },
            error: function (xhr, status, error) {
                alert(gettext("Failed to submit comment."));

            }
        });
    });
    // Toggle reply form
    $container.on('click', '.reply-btn', function () {
        const commentId = $(this).data('id');
        const username = $(this).data('username');
        const currentUser = $(this).data('current-user');
        const $form = $(`#reply-form-${commentId}`);
        const $textarea = $form.find('textarea');
        
        console.log('Reply clicked:', { commentId, username, currentUser }); // Debug log
        
        $form.toggleClass('d-none');
        
        if (!$form.hasClass('d-none')) {
            // Auto-populate with @username if textarea is empty and not replying to self
            if ($textarea.val().trim() === '' && username !== currentUser) {
                $textarea.val(`@${username} `);
                console.log('Auto-added mention:', `@${username} `); // Debug log
            }
            // Set cursor position after any existing content
            $textarea.focus();
            const textLength = $textarea.val().length;
            $textarea[0].setSelectionRange(textLength, textLength);
        } else {
            // Clear the textarea when hiding the form if it only contains the auto-added mention
            const currentValue = $textarea.val().trim();
            if (currentValue === `@${username}` || currentValue === `@${username} `) {
                $textarea.val('');
            }
        }
    });

    // Delete comment - show confirmation modal first
    $container.on('click', '.delete-btn', function () {
        const commentId = $(this).data('id');
        const url = $(this).data('url');
        
        // Store the comment data for deletion
        const deleteModal = $('#deleteCommentModal');
        deleteModal.data('comment-id', commentId);
        deleteModal.data('delete-url', url);
        
        // Show the confirmation modal
        const modalInstance = new bootstrap.Modal(deleteModal[0]);
        modalInstance.show();
    });

    // Handle confirmed deletion
    $(document).on('click', '#confirmDeleteCommentBtn', function () {
        const deleteModal = $('#deleteCommentModal');
        const commentId = deleteModal.data('comment-id');
        const url = deleteModal.data('delete-url');
        const csrftoken = $('input[name=csrfmiddlewaretoken]').first().val();
        
        // Hide the modal first
        const modalInstance = bootstrap.Modal.getInstance(deleteModal[0]);
        modalInstance.hide();
        
        // Perform the deletion
        $.ajax({
            url: url,
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken,
                'X-Requested-With': 'XMLHttpRequest'
            },
            success: function (data) {
                if (data.success) {
                    $(`#comment-${commentId}`).fadeOut(300, function() {
                        $(this).remove();
                    });
                } else {
                    alert(gettext("Failed to delete comment."));
                }
            },
            error: function () {
                alert(gettext("Failed to delete comment."));
            }
        });
    });
});
