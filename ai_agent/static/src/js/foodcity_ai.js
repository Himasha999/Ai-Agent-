/** @odoo-module **/

(function () {
  'use strict';

  function initFoodCityAiWidget() {
    const triggerBtn = document.getElementById('foodcity-ai-trigger');
    const widgetWindow = document.getElementById('foodcity-ai-widget');
    const closeBtn = document.getElementById('fc-btn-close');
    const minimizeBtn = document.getElementById('fc-btn-minimize');
    const chatForm = document.getElementById('fc-chat-form');
    const chatInput = document.getElementById('fc-chat-input');
    const messagesContainer = document.getElementById('fc-messages');
    const suggestionChips = document.querySelectorAll('.fc-chip');

    if (!triggerBtn || !widgetWindow) {
      return;
    }

    // Toggle widget open / close
    function toggleWidget(show) {
      const willShow = show !== undefined ? show : !widgetWindow.classList.contains('active');
      if (willShow) {
        widgetWindow.classList.add('active');
        triggerBtn.style.transform = 'scale(0.9)';
        setTimeout(() => {
          if (chatInput) chatInput.focus();
          scrollToBottom();
        }, 150);
      } else {
        widgetWindow.classList.remove('active');
        triggerBtn.style.transform = '';
      }
    }

    triggerBtn.addEventListener('click', () => toggleWidget());
    if (closeBtn) closeBtn.addEventListener('click', () => toggleWidget(false));
    if (minimizeBtn) minimizeBtn.addEventListener('click', () => toggleWidget(false));

    // Suggestion chips
    suggestionChips.forEach((chip) => {
      chip.addEventListener('click', () => {
        const query = chip.getAttribute('data-query');
        if (query) {
          if (!widgetWindow.classList.contains('active')) {
            toggleWidget(true);
          }
          sendMessage(query);
        }
      });
    });

    // Chat submit
    if (chatForm) {
      chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const text = chatInput.value.trim();
        if (text) {
          sendMessage(text);
          chatInput.value = '';
        }
      });
    }

    // Scroll helper
    function scrollToBottom() {
      if (messagesContainer) {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
      }
    }

    // Show temporary typing indicator
    function showTypingIndicator() {
      const typingEl = document.createElement('div');
      typingEl.className = 'fc-msg fc-msg-assistant fc-typing-row';
      typingEl.innerHTML = `
        <div class="fc-typing">
          <span class="fc-dot"></span>
          <span class="fc-dot"></span>
          <span class="fc-dot"></span>
        </div>
      `;
      messagesContainer.appendChild(typingEl);
      scrollToBottom();
      return typingEl;
    }

    // Append user message
    function appendUserMessage(text) {
      const msgEl = document.createElement('div');
      msgEl.className = 'fc-msg fc-msg-user';
      msgEl.innerHTML = `
        <div class="fc-bubble">
          ${escapeHtml(text)}
        </div>
      `;
      messagesContainer.appendChild(msgEl);
      scrollToBottom();
    }

    // Format markdown bold and linebreaks
    function formatText(text) {
      if (!text) return '';
      let formatted = escapeHtml(text);
      // Replace **text** with <strong>
      formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
      // Replace *text* with <em>
      formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
      // Convert linebreaks
      formatted = formatted.replace(/\n/g, '<br/>');
      return formatted;
    }

    function escapeHtml(string) {
      const entityMap = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      };
      return String(string).replace(/[&<>"']/g, (s) => entityMap[s]);
    }

    // Show toast message inside widget
    function showToast(message, isSuccess = true) {
      const existing = widgetWindow.querySelector('.fc-cart-toast');
      if (existing) existing.remove();

      const toast = document.createElement('div');
      toast.className = 'fc-cart-toast';
      toast.style.background = isSuccess ? '#065f46' : '#991b1b';
      toast.innerHTML = `
        <span>${escapeHtml(message)}</span>
        <span style="cursor:pointer;margin-left:8px;" onclick="this.parentElement.remove()">✕</span>
      `;
      widgetWindow.appendChild(toast);
      setTimeout(() => {
        if (toast.parentElement) toast.remove();
      }, 4000);
    }

    // Update global cart badge if present
    function updateCartBadge(count) {
      if (count === undefined || count === null) return;
      document.querySelectorAll('.my_cart_quantity, .o_wsale_cart_quantity').forEach((el) => {
        el.textContent = count;
        el.style.display = count > 0 ? '' : 'none';
      });
    }

    // Add Single Item to Cart (Seamless Fresh Mart LocalStorage Basket + Backend Sync)
    function addToCartItem(itemData, btnEl) {
      if (!itemData || !itemData.id) return;
      if (btnEl) {
        btnEl.classList.add('fc-btn-loading');
        btnEl.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Adding...';
      }

      // 1. Fresh Mart Front-End Cart (Instant Real-Time Sync)
      try {
        if (typeof window.getFoodMarketCart === 'function' && typeof window.saveFoodMarketCart === 'function') {
          const cart = window.getFoodMarketCart();
          const existingIndex = cart.findIndex((c) => c.id === itemData.id);
          if (existingIndex > -1) {
            cart[existingIndex].qty = Math.round((cart[existingIndex].qty + 1) * 100) / 100;
          } else {
            cart.push({
              id: itemData.id,
              name: itemData.name,
              price: parseFloat(itemData.price || 0),
              qty: 1,
              unit: itemData.unit || 'Unit',
              note: 'Added via Fresh Mart AI Chef',
            });
          }
          window.saveFoodMarketCart(cart);
        }
      } catch (err) {
        console.warn('Local basket sync warning:', err);
      }

      // 2. Also notify backend endpoint
      fetch('/foodcity-ai/add-to-cart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          jsonrpc: '2.0',
          method: 'call',
          params: {
            product_id: itemData.variantId || itemData.id,
            model: itemData.model || 'food.item',
            quantity: 1,
          },
        }),
      })
        .then((r) => r.json())
        .then((json) => {
          const res = json.result || {};
          showToast(`Added '${itemData.name}' to your Fresh Mart basket! 🛒`);
          if (btnEl) {
            btnEl.classList.remove('fc-btn-loading');
            btnEl.classList.add('fc-btn-success');
            btnEl.innerHTML = '<i class="fa fa-check"></i> Added';
            setTimeout(() => {
              btnEl.classList.remove('fc-btn-success');
              btnEl.innerHTML = '<i class="fa fa-shopping-cart"></i> Add';
            }, 2500);
          }
        })
        .catch(() => {
          showToast(`Added '${itemData.name}' to your Fresh Mart basket! 🛒`);
          if (btnEl) {
            btnEl.classList.remove('fc-btn-loading');
            btnEl.classList.add('fc-btn-success');
            btnEl.innerHTML = '<i class="fa fa-check"></i> Added';
            setTimeout(() => {
              btnEl.classList.remove('fc-btn-success');
              btnEl.innerHTML = '<i class="fa fa-shopping-cart"></i> Add';
            }, 2500);
          }
        });
    }

    // Batch Add All Available Products to Cart
    function addBatchProducts(matchesList, btnEl) {
      if (!matchesList || !matchesList.length) return;
      if (btnEl) {
        btnEl.classList.add('fc-btn-loading');
        btnEl.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Adding all...';
      }

      try {
        if (typeof window.getFoodMarketCart === 'function' && typeof window.saveFoodMarketCart === 'function') {
          const cart = window.getFoodMarketCart();
          let addedCount = 0;
          matchesList.forEach((p) => {
            if (p.in_stock && p.id) {
              const existingIndex = cart.findIndex((c) => c.id === p.id);
              if (existingIndex > -1) {
                cart[existingIndex].qty = Math.round((cart[existingIndex].qty + 1) * 100) / 100;
              } else {
                cart.push({
                  id: p.id,
                  name: p.name,
                  price: parseFloat(p.price_num || 0),
                  qty: 1,
                  unit: p.uom || 'Unit',
                  note: 'Added via Fresh Mart AI Chef',
                });
              }
              addedCount++;
            }
          });
          window.saveFoodMarketCart(cart);
          showToast(`Added all ${addedCount} available items to your Fresh Mart basket! 🛒`);
          if (btnEl) {
            btnEl.classList.remove('fc-btn-loading');
            btnEl.classList.add('fc-btn-success');
            btnEl.innerHTML = `<i class="fa fa-check"></i> All ${addedCount} Added!`;
            setTimeout(() => {
              btnEl.classList.remove('fc-btn-success');
              btnEl.innerHTML = '<i class="fa fa-cart-plus"></i> Add All Available';
            }, 3000);
          }
        }
      } catch (err) {
        console.warn('Batch cart add error:', err);
      }
    }

    // Render Recipe Response with Full Ingredients List & Store Matches
    function renderRecipeCard(data) {
      const card = document.createElement('div');
      card.className = 'fc-recipe-card';

      // Header
      let html = `
        <div class="fc-recipe-header">
          <div class="fc-recipe-icon">${data.recipe_icon || '🎂'}</div>
          <div class="fc-recipe-meta">
            <h5>${escapeHtml(data.recipe_title)}</h5>
            <div class="fc-recipe-badges">
              <span>⏱ ${escapeHtml(data.prep_time || '35 mins')}</span>
              <span>👥 ${escapeHtml(data.servings || '8-12 Servings')}</span>
            </div>
          </div>
        </div>
        <div class="fc-recipe-body">
          <p style="font-size:12.5px;color:#475569;margin-bottom:12px;">${escapeHtml(data.description || '')}</p>
          
          <div class="fc-section-title">
            <span>📋 Complete Ingredients Checklist</span>
            <span style="font-size:11px;color:#059669;font-weight:600;">${data.all_ingredients ? data.all_ingredients.length : 0} items</span>
          </div>
          <ul class="fc-ingredients-list">
      `;

      // Ingredients List
      if (data.all_ingredients && data.all_ingredients.length) {
        data.all_ingredients.forEach((ing) => {
          html += `
            <li class="fc-ingredient-item">
              <span class="fc-ingredient-name">
                <i class="fa fa-check-circle" style="color:#10b981;font-size:12px;"></i>
                ${escapeHtml(ing.name)}
              </span>
              <span class="fc-ingredient-amount">${escapeHtml(ing.amount)}</span>
            </li>
          `;
        });
      }
      html += `</ul>`;

      // Store Inventory Matches
      const matches = data.store_matches || [];
      const inStockItems = matches.filter((p) => p.in_stock && p.id);

      if (matches.length) {
        html += `
          <div class="fc-store-matches">
            <div class="fc-store-header">
              <div class="fc-store-title">
                <i class="fa fa-shopping-bag"></i> Fresh Mart In-Store Matches (${matches.length} found)
              </div>
              ${
                inStockItems.length > 1
                  ? `<button class="fc-btn-add-all" id="btn-add-all-recipe"><i class="fa fa-cart-plus"></i> Add All Available</button>`
                  : ''
              }
            </div>
            <div class="fc-product-grid">
        `;

        matches.forEach((p) => {
          html += `
            <div class="fc-product-card">
              <img src="${p.image_url}" alt="${escapeHtml(p.name)}" class="fc-product-thumb" onerror="this.src='/web/static/img/placeholder.png'"/>
              <div class="fc-product-details">
                <div class="fc-product-name" title="${escapeHtml(p.name)}">
                  <a href="${p.url}" target="_blank">${escapeHtml(p.name)}</a>
                </div>
                <div class="fc-product-price-row">
                  <span class="fc-product-price">${escapeHtml(p.price)}</span>
                  <span class="fc-stock-badge ${p.in_stock ? 'fc-stock-in' : 'fc-stock-out'}">
                    ${p.in_stock ? `✓ In Stock` : 'Out of Stock'}
                  </span>
                </div>
              </div>
              ${
                p.in_stock && p.id
                  ? `<button class="fc-btn-add-cart" 
                            data-id="${p.id}" 
                            data-variant-id="${p.variant_id || p.id}" 
                            data-model="${p.model || 'food.item'}"
                            data-name="${escapeHtml(p.name)}" 
                            data-price="${p.price_num || 0}" 
                            data-unit="${escapeHtml(p.uom || 'Unit')}">
                      <i class="fa fa-shopping-cart"></i> Add
                    </button>`
                  : `<span style="font-size:11px;color:#94a3b8;font-weight:600;">Out</span>`
              }
            </div>
          `;
        });

        html += `</div></div>`;
      }

      // Pantry / Missing checklist
      if (data.pantry_items && data.pantry_items.length) {
        html += `
          <div style="background:#fffbeb;border:1px solid #fef3c7;border-radius:6px;padding:8px 10px;margin-bottom:10px;">
            <div style="font-size:11.5px;font-weight:700;color:#92400e;margin-bottom:4px;">
              🏠 Kitchen Pantry Items (Check your home kitchen):
            </div>
            <div style="font-size:11px;color:#78350f;">
              ${data.pantry_items.map((i) => `• ${escapeHtml(i)}`).join('<br/>')}
            </div>
          </div>
        `;
      }

      // Instructions Toggle
      if (data.instructions && data.instructions.length) {
        html += `
          <div class="fc-instructions-toggle">
            <span>👩‍🍳 Step-by-Step Cooking Guide</span>
            <i class="fa fa-chevron-down"></i>
          </div>
          <div class="fc-instructions-content">
            ${data.instructions.map((step) => `<p style="margin-bottom:6px;">${escapeHtml(step)}</p>`).join('')}
          </div>
        `;
      }

      html += `</div>`;
      card.innerHTML = html;

      // Bind Add-to-cart buttons
      card.querySelectorAll('.fc-btn-add-cart').forEach((btn) => {
        btn.addEventListener('click', () => {
          const itemData = {
            id: parseInt(btn.getAttribute('data-id'), 10),
            variantId: parseInt(btn.getAttribute('data-variant-id'), 10),
            model: btn.getAttribute('data-model') || 'food.item',
            name: btn.getAttribute('data-name'),
            price: parseFloat(btn.getAttribute('data-price') || 0),
            unit: btn.getAttribute('data-unit') || 'Unit',
          };
          addToCartItem(itemData, btn);
        });
      });

      // Bind Add All button
      const addAllBtn = card.querySelector('#btn-add-all-recipe');
      if (addAllBtn && inStockItems.length) {
        addAllBtn.addEventListener('click', () => {
          addBatchProducts(inStockItems, addAllBtn);
        });
      }

      // Bind Instructions Accordion
      const toggleEl = card.querySelector('.fc-instructions-toggle');
      const contentEl = card.querySelector('.fc-instructions-content');
      if (toggleEl && contentEl) {
        toggleEl.addEventListener('click', () => {
          contentEl.classList.toggle('open');
          const chevron = toggleEl.querySelector('.fa');
          if (chevron) {
            chevron.classList.toggle('fa-chevron-down');
            chevron.classList.toggle('fa-chevron-up');
          }
          scrollToBottom();
        });
      }

      return card;
    }

    // Render Product Search Response
    function renderProductList(data) {
      const container = document.createElement('div');
      container.className = 'fc-store-matches';
      container.style.marginTop = '10px';

      let html = `
        <div class="fc-store-header">
          <div class="fc-store-title">
            <i class="fa fa-shopping-basket"></i> Found in Fresh Mart Food City
          </div>
        </div>
        <div class="fc-product-grid">
      `;

      data.products.forEach((p) => {
        html += `
          <div class="fc-product-card">
            <img src="${p.image_url}" alt="${escapeHtml(p.name)}" class="fc-product-thumb" onerror="this.src='/web/static/img/placeholder.png'"/>
            <div class="fc-product-details">
              <div class="fc-product-name" title="${escapeHtml(p.name)}">
                <a href="${p.url}" target="_blank">${escapeHtml(p.name)}</a>
              </div>
              <div class="fc-product-price-row">
                <span class="fc-product-price">${escapeHtml(p.price)}</span>
                <span class="fc-stock-badge ${p.in_stock ? 'fc-stock-in' : 'fc-stock-out'}">
                  ${p.in_stock ? `✓ In Stock` : 'Out of Stock'}
                </span>
              </div>
            </div>
            ${
              p.in_stock && p.id
                ? `<button class="fc-btn-add-cart" 
                          data-id="${p.id}" 
                          data-variant-id="${p.variant_id || p.id}" 
                          data-model="${p.model || 'food.item'}"
                          data-name="${escapeHtml(p.name)}" 
                          data-price="${p.price_num || 0}" 
                          data-unit="${escapeHtml(p.uom || 'Unit')}">
                    <i class="fa fa-shopping-cart"></i> Add
                  </button>`
                : `<span style="font-size:11px;color:#94a3b8;font-weight:600;">Out</span>`
            }
          </div>
        `;
      });

      html += `</div>`;
      container.innerHTML = html;

      container.querySelectorAll('.fc-btn-add-cart').forEach((btn) => {
        btn.addEventListener('click', () => {
          const itemData = {
            id: parseInt(btn.getAttribute('data-id'), 10),
            variantId: parseInt(btn.getAttribute('data-variant-id'), 10),
            model: btn.getAttribute('data-model') || 'food.item',
            name: btn.getAttribute('data-name'),
            price: parseFloat(btn.getAttribute('data-price') || 0),
            unit: btn.getAttribute('data-unit') || 'Unit',
          };
          addToCartItem(itemData, btn);
        });
      });

      return container;
    }

    // Send query to AI
    async function sendMessage(text) {
      appendUserMessage(text);
      const typingEl = showTypingIndicator();

      try {
        const response = await fetch('/foodcity-ai/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            jsonrpc: '2.0',
            method: 'call',
            params: { message: text },
          }),
        });

        if (typingEl) typingEl.remove();

        const json = await response.json();
        const res = json.result || {};

        const assistantMsgEl = document.createElement('div');
        assistantMsgEl.className = 'fc-msg fc-msg-assistant';

        const bubble = document.createElement('div');
        bubble.className = 'fc-bubble';

        // Add text reply
        if (res.reply_text) {
          bubble.innerHTML = formatText(res.reply_text);
        } else if (res.reply) {
          bubble.innerHTML = formatText(res.reply);
        } else {
          bubble.innerHTML = "I am ready to help! Ask me for any recipe or products you need.";
        }

        // Add recipe card if matched
        if (res.type === 'recipe_match') {
          bubble.appendChild(renderRecipeCard(res));
        } else if (res.type === 'product_search' && res.products && res.products.length) {
          bubble.appendChild(renderProductList(res));
        }

        assistantMsgEl.appendChild(bubble);
        messagesContainer.appendChild(assistantMsgEl);
        scrollToBottom();
      } catch (err) {
        console.error('Error chatting with Fresh Mart AI:', err);
        if (typingEl) typingEl.remove();

        const errEl = document.createElement('div');
        errEl.className = 'fc-msg fc-msg-assistant';
        errEl.innerHTML = `
          <div class="fc-bubble" style="background:#fee2e2;color:#991b1b;border-color:#fecaca;">
            Sorry, I could not connect to the store assistant. Please check your connection and try again!
          </div>
        `;
        messagesContainer.appendChild(errEl);
        scrollToBottom();
      }
    }
  }

  // Auto initialize on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initFoodCityAiWidget);
  } else {
    initFoodCityAiWidget();
  }
})();
