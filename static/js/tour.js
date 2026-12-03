// CourseInsights — lightweight guided tour.
// Steps are declared in templates with data-tour-* attributes:
//   data-tour-step="1" data-tour-title="..." data-tour-text="..."
// The tour starts automatically the first time a page with steps is visited,
// and can be reopened any time with the "Guide" button in the navbar.

(function () {
    'use strict';

    const STORAGE_PREFIX = 'ci-tour-seen:';

    function readSeen(key) {
        try { return window.localStorage.getItem(STORAGE_PREFIX + key) === '1'; }
        catch (e) { return false; }
    }

    function markSeen(key) {
        try { window.localStorage.setItem(STORAGE_PREFIX + key, '1'); }
        catch (e) { /* storage unavailable: tour simply shows again next time */ }
    }

    function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text) node.textContent = text;
        return node;
    }

    document.addEventListener('DOMContentLoaded', function () {
        const steps = Array.from(document.querySelectorAll('[data-tour-step]'))
            .sort(function (a, b) { return Number(a.dataset.tourStep) - Number(b.dataset.tourStep); });
        if (steps.length === 0) return;

        const pageKey = document.body.dataset.tourPage || window.location.pathname;
        const startBtn = document.getElementById('tourStart');

        // Overlay elements, built once.
        const backdrop = el('div', 'tour-backdrop');
        const spotlight = el('div', 'tour-spotlight');
        const pop = el('div', 'tour-popover');
        pop.setAttribute('role', 'dialog');
        pop.setAttribute('aria-modal', 'false');
        pop.setAttribute('aria-labelledby', 'tourTitle');

        const counter = el('div', 'tour-counter');
        const title = el('h6', 'tour-title');
        title.id = 'tourTitle';
        const body = el('p', 'tour-text');
        body.setAttribute('aria-live', 'polite');

        const actions = el('div', 'tour-actions');
        const skipBtn = el('button', 'btn btn-link btn-sm tour-skip', 'Skip tour');
        const nav = el('div', 'tour-nav');
        const backBtn = el('button', 'btn btn-outline-secondary btn-sm', 'Back');
        const nextBtn = el('button', 'btn btn-primary btn-sm', 'Next');
        [skipBtn, backBtn, nextBtn].forEach(function (b) { b.type = 'button'; });
        nav.append(backBtn, nextBtn);
        actions.append(skipBtn, nav);
        pop.append(counter, title, body, actions);

        let index = -1;
        let previousFocus = null;

        function position() {
            const target = steps[index];
            if (!target) return;
            const rect = target.getBoundingClientRect();
            const pad = 6;

            spotlight.style.top = (rect.top - pad) + 'px';
            spotlight.style.left = (rect.left - pad) + 'px';
            spotlight.style.width = (rect.width + pad * 2) + 'px';
            spotlight.style.height = (rect.height + pad * 2) + 'px';

            const gap = 12;
            const popRect = pop.getBoundingClientRect();
            const vw = document.documentElement.clientWidth;
            const vh = window.innerHeight;

            // Prefer below the target, then above; otherwise pin to the bottom of the viewport.
            let top = rect.bottom + pad + gap;
            if (top + popRect.height > vh - 8) {
                const above = rect.top - pad - gap - popRect.height;
                top = above >= 8 ? above : Math.max(8, vh - popRect.height - 8);
            }
            let left = rect.left + rect.width / 2 - popRect.width / 2;
            left = Math.min(Math.max(16, left), vw - popRect.width - 16);

            pop.style.top = top + 'px';
            pop.style.left = left + 'px';
        }

        function show(i) {
            index = i;
            const target = steps[index];
            counter.textContent = 'Step ' + (index + 1) + ' of ' + steps.length;
            title.textContent = target.dataset.tourTitle || '';
            body.textContent = target.dataset.tourText || '';
            backBtn.disabled = index === 0;
            nextBtn.textContent = index === steps.length - 1 ? 'Done' : 'Next';

            target.scrollIntoView({ block: 'center', behavior: 'smooth' });
            // Position after the smooth scroll settles, and once immediately.
            position();
            window.setTimeout(position, 350);
            nextBtn.focus({ preventScroll: true });
        }

        function open() {
            if (index !== -1) return;
            previousFocus = document.activeElement;
            document.body.append(backdrop, spotlight, pop);
            document.body.classList.add('tour-active');
            window.addEventListener('resize', position);
            window.addEventListener('scroll', position, { passive: true });
            document.addEventListener('keydown', onKey);
            show(0);
        }

        function close() {
            if (index === -1) return;
            index = -1;
            backdrop.remove();
            spotlight.remove();
            pop.remove();
            document.body.classList.remove('tour-active');
            window.removeEventListener('resize', position);
            window.removeEventListener('scroll', position);
            document.removeEventListener('keydown', onKey);
            markSeen(pageKey);
            if (previousFocus && previousFocus.focus) previousFocus.focus({ preventScroll: true });
        }

        function next() { index < steps.length - 1 ? show(index + 1) : close(); }
        function back() { if (index > 0) show(index - 1); }

        function onKey(e) {
            if (e.key === 'Escape') { e.preventDefault(); close(); }
            else if (e.key === 'ArrowRight') { e.preventDefault(); next(); }
            else if (e.key === 'ArrowLeft') { e.preventDefault(); back(); }
        }

        nextBtn.addEventListener('click', next);
        backBtn.addEventListener('click', back);
        skipBtn.addEventListener('click', close);
        backdrop.addEventListener('click', close);

        if (startBtn) {
            startBtn.hidden = false;
            startBtn.addEventListener('click', open);
        }

        if (!readSeen(pageKey)) window.setTimeout(open, 400);
    });
})();
