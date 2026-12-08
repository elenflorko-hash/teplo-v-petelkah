/* ==========================================================
   Тепло в петельках — интерактив страницы
   Меню, фильтр каталога, модальное окно заказа, форма заявки
   ========================================================== */
(function () {
  'use strict';

  var WHATSAPP_PHONE = '79270123646';   // +7 927 012-36-46
  var TELEGRAM_USER = 'Bokiki_Olga';    // @Bokiki_Olga

  /* ---------- Год в подвале ---------- */
  var yearEl = document.getElementById('year');
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* ---------- Мобильное меню ---------- */
  var navToggle = document.getElementById('navToggle');
  var mainNav = document.getElementById('mainNav');

  function closeNav() {
    if (!mainNav) return;
    mainNav.classList.remove('is-open');
    if (navToggle) navToggle.setAttribute('aria-expanded', 'false');
  }

  if (navToggle && mainNav) {
    navToggle.addEventListener('click', function () {
      var open = mainNav.classList.toggle('is-open');
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    mainNav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', closeNav);
    });
  }

  /* ---------- Фильтр каталога ---------- */
  var filterButtons = document.querySelectorAll('.filter-btn');
  var toyCards = document.querySelectorAll('.toy-card');

  filterButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var filter = btn.getAttribute('data-filter');
      filterButtons.forEach(function (b) {
        b.classList.toggle('is-active', b === btn);
        b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
      });
      toyCards.forEach(function (card) {
        var show = filter === 'all' || card.getAttribute('data-category') === filter;
        card.classList.toggle('is-hidden', !show);
      });
    });
  });

  /* ---------- Появление блоков при прокрутке ---------- */
  var revealEls = document.querySelectorAll('.reveal');
  var revealBatch = 0;
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          if (entry.target.classList.contains('archive-card')) {
            entry.target.style.transitionDelay = (revealBatch * 0.09) + 's';
            revealBatch += 1;
            entry.target.addEventListener('transitionend', function clearDelay(ev) {
              if (ev.propertyName === 'opacity') {
                entry.target.style.transitionDelay = '';
                entry.target.removeEventListener('transitionend', clearDelay);
              }
            });
          }
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    revealEls.forEach(function (el) { observer.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add('is-visible'); });
  }

  /* ---------- Уведомления ---------- */
  var toastEl = document.getElementById('toast');
  var toastTimer = null;

  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.hidden = true; }, 4200);
  }

  /* ---------- Отправка в мессенджеры ---------- */
  function openWhatsApp(message) {
    window.open('https://wa.me/' + WHATSAPP_PHONE + '?text=' + encodeURIComponent(message), '_blank', 'noopener');
  }

  function openTelegram(message) {
    function fallbackCopy() {
      var ta = document.createElement('textarea');
      ta.value = message;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); } catch (e) { /* без паники: открываем чат */ }
      document.body.removeChild(ta);
      toast('Сообщение скопировано — вставьте его в чат Telegram');
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(message).then(function () {
        toast('Сообщение скопировано — вставьте его в чат Telegram');
      }).catch(fallbackCopy);
    } else {
      fallbackCopy();
    }
    window.open('https://t.me/' + TELEGRAM_USER, '_blank', 'noopener');
  }

  function sendToMessenger(messenger, message) {
    if (messenger === 'telegram') {
      openTelegram(message);
    } else {
      openWhatsApp(message);
    }
  }

  /* ---------- Кнопка «Оставить отзыв о покупке» ---------- */
  document.querySelectorAll('[data-review-cta]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      openWhatsApp('Здравствуйте, Ольга! Хочу оставить отзыв о вашей игрушке: ');
    });
  });

  /* ---------- Модальное окно заказа из карточки ---------- */
  var modal = document.getElementById('orderModal');
  var modalToy = document.getElementById('modalToy');
  var modalMsg = document.getElementById('modalMsg');
  var modalSend = document.getElementById('modalSend');
  var lastFocused = null;

  function buildToyMessage(toyName) {
    return 'Здравствуйте, Ольга! Меня заинтересовала игрушка «' + toyName +
      '». Подскажите, пожалуйста, какие цвета и размеры доступны и какие сроки изготовления?';
  }

  function openModal(toyName) {
    if (!modal) return;
    lastFocused = document.activeElement;
    if (modalToy) modalToy.textContent = toyName;
    if (modalMsg) modalMsg.value = buildToyMessage(toyName);
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
    var closeBtn = modal.querySelector('.modal-x');
    if (closeBtn) closeBtn.focus();
  }

  function closeModal() {
    if (!modal) return;
    modal.hidden = true;
    document.body.style.overflow = '';
    if (lastFocused && lastFocused.focus) lastFocused.focus();
  }

  document.querySelectorAll('.btn-want').forEach(function (btn) {
    btn.addEventListener('click', function () {
      openModal(btn.getAttribute('data-toy') || 'игрушку из каталога');
    });
  });

  if (modal) {
    modal.querySelectorAll('[data-close]').forEach(function (el) {
      el.addEventListener('click', closeModal);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !modal.hidden) closeModal();
    });
    if (modalSend) {
      modalSend.addEventListener('click', function () {
        var checked = modal.querySelector('input[name="modalMessenger"]:checked');
        var messenger = checked ? checked.value : 'whatsapp';
        var message = modalMsg && modalMsg.value.trim()
          ? modalMsg.value.trim()
          : buildToyMessage(modalToy ? modalToy.textContent : 'игрушку');
        closeModal();
        sendToMessenger(messenger, message);
      });
    }
  }

  /* ---------- Форма быстрой заявки ---------- */
  var leadForm = document.getElementById('leadForm');
  var formNote = document.getElementById('formNote');

  if (leadForm) {
    leadForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var fields = leadForm.querySelectorAll('input[required]');
      var valid = true;
      fields.forEach(function (input) {
        var empty = !input.value.trim();
        input.classList.toggle('is-error', empty);
        if (empty) valid = false;
      });
      if (!valid) {
        if (formNote) {
          formNote.hidden = false;
          formNote.textContent = 'Пожалуйста, заполните все поля — так Ольге будет проще ответить.';
        }
        return;
      }
      var name = leadForm.querySelector('#leadName').value.trim();
      var toy = leadForm.querySelector('#leadToy').value.trim();
      var reply = leadForm.querySelector('#leadReply').value.trim();
      var message = 'Здравствуйте, Ольга! Меня зовут ' + name +
        '. Я хотела бы заказать игрушку: ' + toy +
        '. Ответить удобнее всего сюда: ' + reply + '.';
      var button = e.submitter || e.originalEvent && e.originalEvent.submitter;
      var messenger = button ? button.getAttribute('data-messenger') : 'whatsapp';
      if (formNote) {
        formNote.hidden = false;
        formNote.textContent = messenger === 'telegram'
          ? 'Готово! Сообщение скопировано — вставьте его в открывшемся чате Telegram.'
          : 'Готово! Откроется WhatsApp с готовым сообщением — просто нажмите «отправить».';
      }
      sendToMessenger(messenger || 'whatsapp', message);
    });
    leadForm.querySelectorAll('input').forEach(function (input) {
      input.addEventListener('input', function () { input.classList.remove('is-error'); });
    });
  }
  /* ---------- Лайтбокс фото игрушек ---------- */
  var lightbox = document.getElementById('lightbox');
  var lightboxImg = document.getElementById('lightboxImg');
  var lightboxCap = document.getElementById('lightboxCap');
  var toyPhotos = Array.prototype.slice.call(document.querySelectorAll('.toy-photo'));
  var lightboxIndex = -1;

  function showLightboxPhoto(i) {
    if (!lightbox || !lightboxImg || !toyPhotos.length) return;
    lightboxIndex = (i + toyPhotos.length) % toyPhotos.length;
    var img = toyPhotos[lightboxIndex];
    lightboxImg.src = img.src;
    lightboxImg.alt = img.alt || '';
    if (lightboxCap) {
      var card = img.closest('.toy-card');
      var title = card && card.querySelector('.toy-title');
      var price = card && card.querySelector('.toy-price');
      var text = title ? title.textContent.trim() : (img.getAttribute('data-cap') || (img.alt || '').trim());
      var priceText = price ? price.textContent.replace(/\s+/g, ' ').trim() : '';
      lightboxCap.textContent = priceText ? (text ? text + ' — ' + priceText : priceText) : text;
    }
  }

  function openLightbox(img) {
    if (!lightbox || !lightboxImg) return;
    var i = toyPhotos.indexOf(img);
    showLightboxPhoto(i >= 0 ? i : 0);
    lightbox.hidden = false;
    document.body.style.overflow = 'hidden';
    document.documentElement.style.overflow = 'hidden';
  }

  function closeLightbox() {
    if (!lightbox) return;
    lightbox.hidden = true;
    lightboxIndex = -1;
    if (lightboxImg) lightboxImg.src = '';
    document.body.style.overflow = '';
    document.documentElement.style.overflow = '';
  }

  document.querySelectorAll('.toy-photo').forEach(function (img) {
    img.addEventListener('click', function () { openLightbox(img); });
  });

  if (lightbox) {
    var navPrev = lightbox.querySelector('.lightbox-prev');
    var navNext = lightbox.querySelector('.lightbox-next');
    if (navPrev) navPrev.addEventListener('click', function (e) {
      e.stopPropagation(); showLightboxPhoto(lightboxIndex - 1);
    });
    if (navNext) navNext.addEventListener('click', function (e) {
      e.stopPropagation(); showLightboxPhoto(lightboxIndex + 1);
    });
    lightbox.addEventListener('click', function (e) {
      if (e.target === lightboxCap) return;
      if (e.target.closest('.lightbox-nav') || e.target.closest('.lightbox-x')) return;
      if (e.target !== lightboxImg) closeLightbox();
    });
    document.addEventListener('keydown', function (e) {
      if (lightbox.hidden) return;
      if (e.key === 'Escape') closeLightbox();
      else if (e.key === 'ArrowLeft') showLightboxPhoto(lightboxIndex - 1);
      else if (e.key === 'ArrowRight') showLightboxPhoto(lightboxIndex + 1);
    });
    var touchX = null;
    lightbox.addEventListener('touchstart', function (e) {
      touchX = e.touches[0].clientX;
    }, { passive: true });
    lightbox.addEventListener('touchend', function (e) {
      if (touchX === null) return;
      var dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 40) showLightboxPhoto(lightboxIndex + (dx < 0 ? 1 : -1));
      touchX = null;
    }, { passive: true });
    var closeX = lightbox.querySelector('.lightbox-x');
    if (closeX) closeX.addEventListener('click', function (e) {
      e.stopPropagation(); closeLightbox();
    });
  }
})();
