$(document).ready(function () {
  // Use real data from the backend instead of fake random data
  const chartLabels = window.chartLabels || [];
  const userData = window.userData || [];
  const novelData = window.novelData || [];

  const $novelCtx = $('#novelChart');
  if ($novelCtx.length) {
    const novelChart = new Chart($novelCtx[0].getContext('2d'), {
      type: 'line',
      data: {
        labels: chartLabels,
        datasets: [{
          label: 'Số tiểu thuyết mới',
          data: novelData,
          fill: true,
          backgroundColor: 'rgba(54, 162, 235, 0.2)',
          borderColor: '#36A2EB',
          tension: 0.3
        }]
      },
      options: {
        responsive: true,
        scales: {
          x: {
            ticks: { maxTicksLimit: 10 }
          },
          y: {
            beginAtZero: true,
            ticks: {
              stepSize: 1
            },
            title: {
              display: true,
              text: 'Số lượng'
            }
          }
        }
      }
    });
  }

  const $userCtx = $('#userChart');
  if ($userCtx.length) {
    const userChart = new Chart($userCtx[0].getContext('2d'), {
      type: 'bar',
      data: {
        labels: chartLabels,
        datasets: [{
          label: 'Số lượng người dùng mới',
          data: userData,
          backgroundColor: 'rgba(75, 192, 192, 0.6)',
          borderColor: 'rgba(75, 192, 192, 1)',
          borderWidth: 1
        }]
      },
      options: {
        responsive: true,
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              stepSize: 1
            }
          }
        }
      }
    });
  }
});
