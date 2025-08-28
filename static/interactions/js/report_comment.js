/* global gettext */

$(document).on("submit", ".report-form", function (e) {
  e.preventDefault();

  const $form = $(this);
  const url = $form.data("url");
  const commentId = $form.data("comment-id");

  // Lấy formData có cả CSRF
  const formData = $form.serialize();

  $.ajax({
    type: "POST",
    url: url,
    data: formData,
    dataType: "json",
    headers: {
      "X-CSRFToken": $form.find("[name=csrfmiddlewaretoken]").val()
    },
    success: function (resp) {
      $("#reportModal" + commentId).modal("hide");
      
      // Create and show Django-style message
      const messageHtml = `
        <div class="alert alert-success alert-dismissible fade show" role="alert" style="position: relative; z-index: 9999; margin-top: 20px;">
          <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
          <i class="bx bx-check-circle me-2"></i>
          <div class="flex-grow-1">${resp.message || gettext("Báo cáo thành công!")}</div>
        </div>
      `;
      
      // Find or create messages container
      let $messagesContainer = $('.messages-container');
      
      if ($messagesContainer.length === 0) {
        $messagesContainer = $('<div class="messages-container" style="position: relative; z-index: 9999; padding: 20px 0;"></div>');
        // Target the first container (messages display area)
        let $targetContainer = $('.container.mt-5.pt-4').first();
        if ($targetContainer.length === 0) {
          $targetContainer = $('.main__container').first();
        }
        $targetContainer.append($messagesContainer);
      }
      
      // Add message and auto-hide after 5 seconds
      const $alert = $(messageHtml);
      $messagesContainer.append($alert);
      
      // Scroll to the message to ensure it's visible
      $('html, body').animate({
        scrollTop: $messagesContainer.offset().top - 100
      }, 500);
      
      setTimeout(() => {
        $alert.alert('close');
      }, 5000);
      
      $form.find("button[type=submit]").prop("disabled", true);
    },
    error: function (xhr) {
      if (xhr.status === 302) {
        // Redirect to login page if not authenticated
        window.location.href = "/accounts/login/?next=" + encodeURIComponent(window.location.pathname);
      } else if (xhr.status === 400) {
                // lấy message trả về từ view
                let msg = gettext("Bạn đã báo cáo bình luận này rồi.");
                try {
                    msg = JSON.parse(xhr.responseText).error || msg;
                } catch (e) {}
                alert(msg);
            } else {
                alert(gettext("Có lỗi xảy ra. Vui lòng thử lại."));
            }
    }
  });
});
