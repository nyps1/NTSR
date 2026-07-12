// app/static/js/ehs_dashboard.js

document.addEventListener("DOMContentLoaded", function () {
  const data = window.EHSDashboardData || {};

  // =========================
  // Data from Flask
  // =========================
  const riskLabels = data.riskLabels || [];
  const riskValues = data.riskValues || [];

  const cpLabels = data.cpLabels || [];
  const cpRates = data.cpRates || [];
  const cpPassCounts = data.cpPassCounts || [];
  const cpTotalCounts = data.cpTotalCounts || [];

  const cpMonthlyLabels = data.cpMonthlyLabels || [];

  const cp1MonthlyPass = data.cp1MonthlyPass || [];
  const cp1MonthlyFail = data.cp1MonthlyFail || [];
  const cp1MonthlyPending = data.cp1MonthlyPending || [];

  const cp2MonthlyPass = data.cp2MonthlyPass || [];
  const cp2MonthlyFail = data.cp2MonthlyFail || [];
  const cp2MonthlyPending = data.cp2MonthlyPending || [];

  const funnelLabels = data.funnelLabels || [];
  const funnelValues = data.funnelValues || [];
  const funnelSummaryData = data.funnelSummaryData || {};

  const cp1MonthlyDetails = data.cp1MonthlyDetails || {};
  const cp2MonthlyDetails = data.cp2MonthlyDetails || {};

  // =========================
    // Chart.js Value Label Plugin
    // =========================
    const valueLabelPlugin = {
    id: "valueLabelPlugin",

    afterDatasetsDraw(chart, args, pluginOptions) {
        const {
        ctx,
        data,
        chartArea
        } = chart;

        if (!data || !data.datasets) {
        return;
        }

        const options = pluginOptions || {};
        const formatter = options.formatter || function(value) {
        return value;
        };

        const color = options.color || "#212529";
        const fontSize = options.fontSize || 11;
        const fontWeight = options.fontWeight || "600";
        const showZero = options.showZero || false;
        const offset = options.offset || 6;
        const mode = options.mode || "default";

        ctx.save();

        ctx.font = `${fontWeight} ${fontSize}px Arial`;
        ctx.fillStyle = color;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        data.datasets.forEach(function(dataset, datasetIndex) {
        const meta = chart.getDatasetMeta(datasetIndex);

        if (!meta || meta.hidden) {
            return;
        }

        meta.data.forEach(function(element, index) {
            const rawValue = dataset.data[index];

            if ((rawValue === 0 || rawValue === null || rawValue === undefined) && !showZero) {
            return;
            }

            const label = formatter(rawValue, {
            chart,
            dataset,
            datasetIndex,
            index
            });

            if (!label && label !== 0) {
            return;
            }

            const position = element.tooltipPosition();

            let x = position.x;
            let y = position.y;

            // Horizontal bar，例如 Funnel
            if (chart.options.indexAxis === "y") {
            ctx.textAlign = "left";
            x = position.x + offset;
            y = position.y;

            if (x > chartArea.right - 10) {
                x = chartArea.right - 10;
                ctx.textAlign = "right";
            }
            }
            // Stacked monthly bar，只顯示在每段中間
            else if (mode === "stackSegment") {
                const props = element.getProps(
                    ["x", "y", "base", "width", "height"],
                    true
                );

                const segmentHeight = Math.abs(props.base - props.y);

                // segment 太小就不要顯示，避免文字擠在一起或被裁切
                const minSegmentHeight = options.minSegmentHeight || 14;

                if (segmentHeight < minSegmentHeight) {
                    return;
                }

                ctx.textAlign = "center";
                ctx.textBaseline = "middle";

                x = props.x;

                // ✅ 關鍵：把文字放在這一段 stacked bar 的正中間
                y = (props.y + props.base) / 2;
                }
            // 一般 vertical bar，顯示在上方
            else {
            ctx.textAlign = "center";
            x = position.x;
            y = position.y - offset;

            if (y < chartArea.top + 8) {
                y = chartArea.top + 8;
            }
            }

            ctx.fillText(label, x, y);
        });
        });

        ctx.restore();
    }
    };


  // =========================
  // Common Helpers
  // =========================
  function escapeHtml(value) {
    if (value === null || value === undefined || value === "") {
      return "—";
    }

    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function getElement(id) {
    return document.getElementById(id);
  }

  function setCursorPointer(event, elements, chart) {
    if (chart && chart.canvas) {
      chart.canvas.style.cursor = elements.length ? "pointer" : "default";
    }
  }

  function getBadgeClass(status) {
    if (status === "Passed") {
      return "bg-primary";
    }

    if (status === "Requires action") {
      return "bg-danger";
    }

    if (status === "Cancel" || status === "cancel") {
      return "bg-secondary";
    }

    return "bg-secondary";
  }


  // =========================
  // Filter Toggle Logic
  // =========================
  function setupDashboardFilters() {
    const toggleMap = {
      toggle_ntsr_month: ["filter_ntsr_month", "filter_ntsr_month_end"],
      toggle_pgp_type: ["filter_pgp_type"],
      toggle_product_project: ["filter_product_project"],
      toggle_module: ["filter_module"],
      toggle_coordinator: ["filter_coordinator"],
      toggle_pr_issuer_dept: ["filter_pr_issuer_dept"],
      toggle_planned_pr: ["filter_planned_pr", "filter_planned_pr_end"],
      toggle_planned_entry: ["filter_planned_entry", "filter_planned_entry_end"]
    };

    Object.keys(toggleMap).forEach(function (toggleId) {
      const toggle = getElement(toggleId);
      const fieldIds = toggleMap[toggleId];

      if (!toggle) {
        return;
      }

      function hasValueInFields() {
        return fieldIds.some(function (fieldId) {
          const field = getElement(fieldId);

          if (!field) {
            return false;
          }

          const inputs = field.querySelectorAll("[data-filter-input]");

          return Array.from(inputs).some(function (input) {
            return input.value && input.value.trim() !== "";
          });
        });
      }

      function applyVisibility(checked) {
        fieldIds.forEach(function (fieldId) {
          const field = getElement(fieldId);

          if (!field) {
            return;
          }

          const inputs = field.querySelectorAll("[data-filter-input]");

          if (checked) {
            field.classList.remove("d-none");
            inputs.forEach(function (input) {
              input.disabled = false;
            });
          } else {
            field.classList.add("d-none");
            inputs.forEach(function (input) {
              input.disabled = true;
              input.value = "";
            });
          }
        });
      }

      // If filter already has value from query string, auto show it.
      if (hasValueInFields()) {
        toggle.checked = true;

        fieldIds.forEach(function (fieldId) {
          const field = getElement(fieldId);

          if (!field) {
            return;
          }

          field.classList.remove("d-none");

          const inputs = field.querySelectorAll("[data-filter-input]");
          inputs.forEach(function (input) {
            input.disabled = false;
          });
        });
      } else {
        applyVisibility(false);
      }

      toggle.addEventListener("change", function () {
        applyVisibility(toggle.checked);
      });
    });
  }


    // =========================
    // CP Pass Rate Chart
    // =========================
    function renderCpPassRateChart() {
    const canvas = getElement("cpPassRateChart");

    if (!canvas || !cpLabels.length) {
        return;
    }

    new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
        labels: cpLabels,
        datasets: [
            {
            label: "Pass Rate (%)",
            data: cpRates,
            backgroundColor: [
                "rgba(13, 110, 253, 0.75)",
                "rgba(0, 86, 179, 0.80)",
                "rgba(15, 35, 140, 0.85)"
            ],
            borderRadius: 6
            }
        ]
        },
        options: {
        responsive: true,

        // ✅ 給上方 label 留空間
        layout: {
            padding: {
            top: 24
            }
        },

        plugins: {
            valueLabelPlugin: {
            formatter: function(value, context) {
                const index = context.index;

                const pass = cpPassCounts[index] || 0;
                const total = cpTotalCounts[index] || 0;

                // ✅ 顯示 pass / total
                return `${pass} / ${total}`;
            },
            color: "#212529",
            fontSize: 12,
            fontWeight: "700",

            // ✅ 數字距離 bar 頂端
            offset: 10,

            // ✅ 不額外上下偏移
            yAdjust: 0,

            showZero: true
            },

            tooltip: {
            callbacks: {
                label: function(context) {
                const index = context.dataIndex;

                const rate = context.raw || 0;
                const pass = cpPassCounts[index] || 0;
                const total = cpTotalCounts[index] || 0;

                return `${rate}% (${pass} / ${total})`;
                }
            }
            }
        },

        scales: {
            y: {
            beginAtZero: true,

            // ✅ 原本 100% 的 bar 上方沒有空間，所以加到 110
            max: 100,

            ticks: {
                callback: function(value) {
                // ✅ 不顯示 110% 這個 tick
                if (value > 100) {
                    return "";
                }

                return value + "%";
                }
            }
            }
        }
        },

        plugins: [valueLabelPlugin]
    });
    }

  // =========================
  // Risk Type Distribution Chart
  // =========================
  function renderRiskChart() {
    
    const canvas = getElement("riskChart");

    if (!canvas || !riskLabels.length) {
      return;
    }

    new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
            labels: riskLabels,
            datasets: [
            {
                label: "Risk Count",
                data: riskValues,
                backgroundColor: "rgba(220, 53, 69, 0.7)",
                borderRadius: 6
            }
            ]
        },
        options: {
            responsive: true,
            plugins: {
            valueLabelPlugin: {
                formatter: function(value) {
                return value;
                },
                color: "#212529",
                fontSize: 11,
                fontWeight: "700",
                offset: 8
            }
            },
            scales: {
            y: {
                beginAtZero: true,
                ticks: {
                precision: 0
                }
            }
            }
        },
        plugins: [valueLabelPlugin]
        });
    }


  // =========================
  // Funnel Summary Renderer
  // =========================
  function renderFunnelSummary(stageName) {
    const title = getElement("funnelSummaryTitle");
    const body = getElement("funnelSummaryBody");

    if (!title || !body) {
      return;
    }

    const rows = funnelSummaryData[stageName] || [];

    title.textContent = stageName + " Funnel Summary";

    if (!rows.length) {
      body.innerHTML = `
        <tr>
          <td colspan="7" class="text-muted text-center py-4">
            No issue found for ${escapeHtml(stageName)}.
          </td>
        </tr>
      `;
      return;
    }

    body.innerHTML = rows.map(function (item) {
      const step = String(stageName || "").toLowerCase();
      const isUserDashboard = window.location.pathname.startsWith("/user");
      const viewUrl = isUserDashboard 
        ? `/user/requests/${item.id}` 
        : `/ehs/review/${item.id}?step=${encodeURIComponent(step)}`;

      let viewButtonHtml = '';
      if (isUserDashboard || item.can_review !== false) {
        viewButtonHtml = `<a href="${viewUrl}" class="btn btn-sm btn-outline-primary">View</a>`;
      } else {
        viewButtonHtml = `<button class="btn btn-sm btn-outline-secondary" disabled title="You do not have permission to review this stage" style="cursor: not-allowed;">View (Forbidden)</button>`;
      }

      return `
        <tr>
          <td>${escapeHtml(item.ntsr_no)}</td>
          <td>${escapeHtml(item.part_no)}</td>
          <td>${escapeHtml(item.part_description)}</td>
          <td>${escapeHtml(item.function_description)}</td>
          <td>${escapeHtml(item.pr_issuer_dept)}</td>
          <td>${escapeHtml(item.coordinator)}</td>
          <td class="text-end">
            ${viewButtonHtml}
          </td>
        </tr>
      `;
    }).join("");
  }


  // =========================
  // Safety Risk Funnel Chart
  // =========================
  function renderSafetyFunnelChart() {
    const canvas = getElement("safetyFunnelChart");

    if (!canvas || !funnelLabels.length) {
      return;
    }

    new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
            labels: funnelLabels,
            datasets: [
            {
                label: "Issue Count",
                data: funnelValues,
                backgroundColor: "rgba(15, 35, 140, 0.85)",
                borderRadius: 6
            }
            ]
        },
        options: {
            indexAxis: "y",
            responsive: true,
            plugins: {
            legend: {
                display: false
            },
            valueLabelPlugin: {
                formatter: function(value) {
                return value;
                },
                color: "#212529",
                fontSize: 11,
                fontWeight: "700",
                offset: 8
            },
            tooltip: {
                callbacks: {
                label: function (context) {
                    return context.raw + " case(s)";
                }
                }
            }
            },
            scales: {
            x: {
                beginAtZero: true,
                ticks: {
                precision: 0
                }
            }
            },
            onClick: function (event, elements) {
            if (!elements.length) {
                return;
            }

            const index = elements[0].index;
            const stageName = funnelLabels[index];

            renderFunnelSummary(stageName);
            },
            onHover: setCursorPointer
        },
        plugins: [valueLabelPlugin]
        });

    renderFunnelSummary("CP0");
  }


  // =========================
  // Monthly Detail Renderer
  // =========================
  function renderMonthlyDetail(type, monthIndex) {
    const title = getElement("monthlyDetailTitle");
    const body = getElement("monthlyDetailBody");
    const card = getElement("monthlyDetailCard");

    if (!body) {
      return;
    }

    const month = cpMonthlyLabels[monthIndex] || "Unknown Month";

    let rows = [];
    let titleText = "";

    if (type === "cp1") {
      rows = cp1MonthlyDetails[month] || [];
      titleText = `PR submissions and CP1 results - ${month}`;
    } else if (type === "cp2") {
      rows = cp2MonthlyDetails[month] || [];
      titleText = `Tool ETA and CP2 results - ${month}`;
    } else {
      return;
    }

    if (title) {
      title.textContent = titleText;
    }

    if (!rows.length) {
      body.innerHTML = `
        <tr>
          <td colspan="9" class="text-muted text-center py-4">
            No request detail found for ${escapeHtml(month)}.
          </td>
        </tr>
      `;

      if (card) {
        card.scrollIntoView({
          behavior: "smooth",
          block: "start"
        });
      }

      return;
    }

    body.innerHTML = rows.map(function (item) {
      const status = item.status || "Awaiting Review";
      const badgeClass = getBadgeClass(status);
      const step = item.step || type;
      const isUserDashboard = window.location.pathname.startsWith("/user");
      const viewUrl = isUserDashboard 
        ? `/user/requests/${item.id}` 
        : `/ehs/review/${item.id}?step=${encodeURIComponent(step)}`;

      return `
        <tr>
          <td>${escapeHtml(item.ntsr_no)}</td>
          <td>${escapeHtml(item.part_no)}</td>
          <td>${escapeHtml(item.part_description)}</td>
          <td>${escapeHtml(item.function_description)}</td>
          <td>${escapeHtml(item.pr_issuer_dept)}</td>
          <td>${escapeHtml(item.coordinator)}</td>
          <td>${escapeHtml(item.planned_date)}</td>
          <td>
            <span class="badge ${badgeClass}">
              ${escapeHtml(status)}
            </span>
          </td>
          <td class="text-end">
            <a href="${viewUrl}"
              class="btn btn-sm btn-outline-primary"
            >
              View
            </a>
          </td>
        </tr>
      `;
    }).join("");

    if (card) {
      card.scrollIntoView({
        behavior: "smooth",
        block: "start"
      });
    }
  }


  // =========================
  // CP1 Monthly Chart
  // =========================
  function renderCp1MonthlyChart() {
    const canvas = getElement("cp1MonthlyChart");

    if (!canvas || !cpMonthlyLabels.length) {
      return;
    }

    new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
            labels: cpMonthlyLabels,
            datasets: [
            {
                label: "CP1 Awaiting review",
                data: cp1MonthlyPending,
                backgroundColor: "rgba(108, 117, 125, 0.75)",
                borderRadius: 6
            },
            {
                label: "CP1 Passed",
                data: cp1MonthlyPass,
                backgroundColor: "rgba(15, 35, 140, 0.85)",
                borderRadius: 6
            },
            {
                label: "CP1 Requires action",
                data: cp1MonthlyFail,
                backgroundColor: "rgba(139, 0, 0, 0.85)",
                borderRadius: 6
            }
            ]
        },
        options: {
            responsive: true,
            plugins: {
            valueLabelPlugin: {
                mode: "stackSegment",
                formatter: function(value) {
                    return value > 0 ? value : "";
                },
                color: "#ffffff",
                fontSize: 10,
                fontWeight: "700",
                showZero: false,

                // ✅ segment 高度太小就不顯示數字，避免擠壓
                minSegmentHeight: 16,

                // ✅ stacked bar 文字已經置中了，不要再往下或往上推
                yAdjust: 0
            },
            tooltip: {
                mode: "index",
                intersect: false
            }
            },
            onClick: function (event, elements) {
            if (!elements.length) {
                return;
            }

            const monthIndex = elements[0].index;
            renderMonthlyDetail("cp1", monthIndex);
            },
            onHover: setCursorPointer,
            scales: {
            x: {
                stacked: true,
                ticks: {
                maxRotation: 45,
                minRotation: 45
                }
            },
            y: {
                stacked: true,
                beginAtZero: true,
                ticks: {
                precision: 0
                }
            }
            }
        },
        plugins: [valueLabelPlugin]
        });
  }


    // =========================
    // CP2 Monthly Chart
    // =========================
    function renderCp2MonthlyChart() {
    const canvas = getElement("cp2MonthlyChart");

    if (!canvas || !cpMonthlyLabels.length) {
        return;
    }

    new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
        labels: cpMonthlyLabels,
        datasets: [
            {
            label: "CP2 Awaiting review",
            data: cp2MonthlyPending,
            backgroundColor: "rgba(108, 117, 125, 0.75)",
            borderRadius: 6
            },
            {
            label: "CP2 Passed",
            data: cp2MonthlyPass,
            backgroundColor: "rgba(15, 35, 140, 0.85)",
            borderRadius: 6
            },
            {
            label: "CP2 Requires action",
            data: cp2MonthlyFail,
            backgroundColor: "rgba(139, 0, 0, 0.85)",
            borderRadius: 6
            }
        ]
        },
        options: {
        responsive: true,
        plugins: {
            valueLabelPlugin: {
            mode: "stackSegment",
            formatter: function(value) {
                return value > 0 ? value : "";
            },
            color: "#ffffff",
            fontSize: 10,
            fontWeight: "700",
            showZero: false,
            minSegmentHeight: 16,
            yAdjust: 0
            },
            tooltip: {
            mode: "index",
            intersect: false
            }
        },
        onClick: function (event, elements) {
            if (!elements.length) {
            return;
            }

            const monthIndex = elements[0].index;
            renderMonthlyDetail("cp2", monthIndex);
        },
        onHover: setCursorPointer,
        scales: {
            x: {
            stacked: true,
            ticks: {
                maxRotation: 45,
                minRotation: 45
            }
            },
            y: {
            stacked: true,
            beginAtZero: true,
            ticks: {
                precision: 0
            }
            }
        }
        },
        plugins: [valueLabelPlugin]
    });
    }


  // =========================
  // Initial Render
  // =========================
  setupDashboardFilters();

  renderCpPassRateChart();
  renderRiskChart();
  renderSafetyFunnelChart();
  renderCp1MonthlyChart();
  renderCp2MonthlyChart();
});