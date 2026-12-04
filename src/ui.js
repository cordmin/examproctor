// 공통 UI 조각.
// 아이콘, 토스트, 확인 모달, 날짜 포맷, 날짜×교시 표 헬퍼.

window.icon = (name, cls = 'w-4 h-4') => `<svg class="${cls}"><use href="#i-${name}"/></svg>`;

window.showToast = function(message, type = 'success') {
    const toast = document.getElementById('toast-notification');
    const mark = type === 'success'
        // 진한 남색 바탕 위라서 밝은 초록·빨강을 쓴다.
        ? `<span class="flex-shrink-0 flex items-center justify-center" style="color:#4ADE80">${icon('check-circle', 'w-5 h-5')}</span>`
        : `<span class="flex-shrink-0 flex items-center justify-center" style="color:#F87171">${icon('alert', 'w-5 h-5')}</span>`;
    // 얇은 연두 테두리는 아이콘보다 연해 보여서 한 단계 진한 초록을 쓴다.
    toast.style.borderColor = type === 'success' ? '#22C55E' : '#F87171';
    toast.innerHTML = `${mark}<span class="whitespace-pre-line leading-relaxed">${message}</span>`;
    toast.classList.remove('-translate-y-10', 'opacity-0', 'pointer-events-none');
    clearTimeout(toastTimeout);
    toastTimeout = setTimeout(() => {
        toast.classList.add('-translate-y-10', 'opacity-0', 'pointer-events-none');
    }, type === 'error' ? 5000 : 3000);
};

window.openConfirmModal = function(title, msg, confirmText, callback, cancelText = '취소') {
    // 제목 옆 경고 아이콘은 그대로 두고 <span> 안의 글자만 바꾼다.
    document.querySelector('#confirm-modal-title span').innerText = title;
    document.getElementById('confirm-modal-msg').innerHTML = msg;
    const btn = document.getElementById('confirm-modal-btn');
    btn.innerText = confirmText;
    const cancel = document.getElementById('confirm-modal-cancel');
    cancel.innerText = cancelText || '';
    cancel.hidden = cancelText === null; // null 이면 확인 버튼만 있는 안내 창
    confirmCallback = callback;
    const m = document.getElementById('confirm-modal');
    m.classList.remove('hidden');
    m.focus();
};

window.closeConfirmModal = function() {
    confirmCallback = null;
    document.getElementById('confirm-modal').classList.add('hidden');
};

window.executeConfirm = function() {
    if(confirmCallback) confirmCallback();
    closeConfirmModal();
};

function formatBeautifulDate(dateStr) {
    if(!dateStr) return "";
    const [y, m, d] = dateStr.split('-'); const dateObj = new Date(y, parseInt(m)-1, d); const days = ['일','월','화','수','목','금','토'];
    return `${parseInt(m)}월 ${parseInt(d)}일(${days[dateObj.getDay()]})`;
}

function formatHomeroom(val) {
    if(!val) return "";
    let m = val.match(/^(\d+)-(\d+)$/);
    if(m) return `${m[1]}-${m[2]}`;
    return val;
}

function naturalSortKey(a, b) {
    return a.localeCompare(b, undefined, {numeric: true, sensitivity: 'base'});
}

// ── 날짜 x 교시 표 공통 ──────────────────────────────────────────────────
// 시험교과/배정제외/배정결과 탭이 모두 '날짜를 묶고 그 아래 교시를 펼치는' 같은 표를 쓴다.

function groupPeriodsByDate() {
    const periodsByDate = {};
    appData.periods.forEach(p => (periodsByDate[p.date] ||= []).push(p));
    return { periodsByDate, dates: Object.keys(periodsByDate).sort() };
}

// 날짜가 바뀌는 경계에는 굵은 세로선, 표 맨 왼쪽 데이터 칸에는 굵은 왼쪽 선.
// .border-thick / .border-edge 는 index.html 에 정의된 !important 유틸이다.
// (Tailwind 의 border-l-4 는 th,td 기본 테두리 규칙과 충돌해 쓰지 않는다)
function cellBorders(periodsByDate, dates, dIdx, pIdx) {
    const lastOfDate = pIdx === periodsByDate[dates[dIdx]].length - 1;
    const thick = lastOfDate ? 'border-thick' : '';
    const firstCol = (dIdx === 0 && pIdx === 0) ? 'border-edge' : '';
    return `${thick} ${firstCol}`;
}



function emptyTableRows(columns, rows = 6) {
    return Array.from({length: rows}, () => `<tr aria-hidden="true" data-empty-row>${'<td class="border border-line h-10">&nbsp;</td>'.repeat(columns)}</tr>`).join('');
}

function build2RowDatePeriodHeaderParts(periodsByDate, dates, periodClass) {
    if (!dates.length) return {
        row1: '<th class="p-2 border-b border-thick border-line bg-[#F1F5F9]">시험일</th>',
        row2: '<th class="p-2 border-b border-thick border-line bg-[#F1F5F9]">교시</th>',
    };
    let row1 = '';
    let row2 = '';
    dates.forEach((d, dIdx) => {
        const periods = periodsByDate[d];
        const borderR = `border-thick ${dIdx === 0 ? 'border-edge' : ''}`;
        row1 += `<th colspan="${periods.length}" class="py-1.5 px-2 font-bold text-center border-b border-line text-text-main text-[13.5px] bg-[#F1F5F9] ${borderR}">${formatBeautifulDate(d)}</th>`;
        periods.forEach((p, pIdx) => {
            const isLastP = pIdx === periods.length - 1;
            const bClass = `${isLastP ? 'border-thick' : 'border-r border-line'} ${dIdx === 0 && pIdx === 0 ? 'border-edge' : ''}`;
            row2 += `<th class="py-2 px-1 font-bold text-text-main text-center bg-[#F1F5F9] border-b border-line ${bClass} ${periodClass}">${p.name}</th>`;
        });
    });
    return { row1, row2 };
}

// 모든 select는 원래 값/이벤트를 유지하고 같은 버튼과 목록으로 표시한다.
const appSelectMenu = document.getElementById('grade-subject-menu');
let appSelectTrigger = null;

function closeAppSelect(restoreFocus = false) {
    appSelectMenu.hidden = true;
    if (appSelectTrigger) {
        appSelectTrigger.setAttribute('aria-expanded', 'false');
        if (restoreFocus) appSelectTrigger.focus();
    }
    appSelectTrigger = null;
}

function refreshDropdowns() {
    document.querySelectorAll('select:not(.flatpickr-monthDropdown-months)').forEach(select => {
        let button = select.nextElementSibling;
        if (!button?.classList.contains('app-select-btn')) {
            button = document.createElement('button');
            button.type = 'button';
            button.className = `${select.className} app-select-btn${select.classList.contains('grade-subject-source') ? ' grade-subject-btn' : ''}`;
            button.classList.remove('app-select-source');
            if (select.id) button.id = `${select.id}-dropdown`;
            button.setAttribute('aria-haspopup', 'listbox');
            button.setAttribute('aria-controls', 'grade-subject-menu');
            button.setAttribute('aria-expanded', 'false');
            button.innerHTML = '<span></span><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
            select.after(button);
            select.classList.add('app-select-source');
            button.onclick = event => { event.stopPropagation(); openAppSelect(button, select); };
            button.onkeydown = event => {
                if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
                    event.preventDefault(); openAppSelect(button, select);
                }
            };
            select.addEventListener('change', refreshDropdowns);
        }
        const label = select.selectedOptions[0]?.textContent || '선택';
        if (button.firstElementChild.textContent !== label) button.firstElementChild.textContent = label;
        button.disabled = select.disabled;
        button.setAttribute('aria-label', select.getAttribute('aria-label') || label);
    });
}

function openAppSelect(button, select) {
    const wasOpen = appSelectTrigger === button;
    closeAppSelect();
    if (wasOpen || select.disabled) return;
    appSelectTrigger = button;
    appSelectMenu.replaceChildren();
    // grid-select: <optgroup> 마다 제목(label + data-count)과 4칸 바둑판, 첫 빈 안내 항목은 뺀다.
    const isGrid = select.classList.contains('grid-select');
    appSelectMenu.classList.toggle('grid-menu', isGrid);
    if (isGrid) select.querySelectorAll('optgroup').forEach(group => {
        const head = document.createElement('div');
        head.className = 'grid-menu-head';
        head.dataset.state = group.dataset.state || '';
        head.textContent = group.label;
        if (group.dataset.count) head.insertAdjacentHTML('beforeend', `<span>${group.dataset.count}</span>`);
        const grid = document.createElement('div');
        grid.className = 'grid-menu-grid';
        grid.dataset.state = group.dataset.state || '';
        appSelectMenu.append(head, grid);
    });
    const grids = appSelectMenu.querySelectorAll('.grid-menu-grid');
    [...select.options].forEach((source, index) => {
        if (isGrid && source.parentElement.tagName !== 'OPTGROUP') return;
        const option = document.createElement('button');
        option.type = 'button';
        option.setAttribute('role', 'option');
        option.setAttribute('aria-selected', String(index === select.selectedIndex));
        option.textContent = source.textContent;
        if (source.dataset.sub) option.insertAdjacentHTML('beforeend', `<small>${source.dataset.sub}</small>`);
        option.disabled = source.disabled || source.parentElement.disabled === true;
        option.onclick = event => {
            event.stopPropagation();
            closeAppSelect();
            select.selectedIndex = index;
            select.dispatchEvent(new Event('input', { bubbles: true }));
            select.dispatchEvent(new Event('change', { bubbles: true }));
            refreshDropdowns();
            (document.getElementById(button.id) || button).focus({ preventScroll: true });
        };
        (isGrid ? grids[[...select.querySelectorAll('optgroup')].indexOf(source.parentElement)] : appSelectMenu).appendChild(option);
    });
    if (!appSelectMenu.children.length) { closeAppSelect(); return; }
    button.setAttribute('aria-expanded', 'true');
    appSelectMenu.setAttribute('aria-label', button.getAttribute('aria-label'));
    appSelectMenu.hidden = false;
    const zoom = parseFloat(document.documentElement.style.zoom) || 1;
    const rect = button.getBoundingClientRect();
    appSelectMenu.style.width = `${rect.width / zoom}px`;
    appSelectMenu.style.maxHeight = `${Math.min(300, Math.max(60, Math.max(window.innerHeight - rect.bottom - 8, rect.top - 8)) / zoom)}px`;
    const { width, height } = appSelectMenu.getBoundingClientRect();
    appSelectMenu.style.left = `${Math.max(4, Math.min(rect.left, window.innerWidth - width - 4)) / zoom}px`;
    appSelectMenu.style.top = `${(rect.bottom + height + 4 <= window.innerHeight ? rect.bottom + 4 : Math.max(4, rect.top - height - 4)) / zoom}px`;
    const selected = appSelectMenu.querySelector('[aria-selected="true"]:not(:disabled)') || appSelectMenu.querySelector('button:not(:disabled)');
    selected?.focus({ preventScroll: true });
    if (selected) appSelectMenu.scrollTop = Math.max(0, selected.offsetTop - appSelectMenu.clientHeight / 2 + selected.offsetHeight / 2);
}

appSelectMenu.addEventListener('keydown', event => {
    if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); closeAppSelect(true); }
    else if (event.key === 'Tab') closeAppSelect(true);
    else if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
        event.preventDefault();
        const options = [...appSelectMenu.querySelectorAll('button:not(:disabled)')];
        if (!options.length) return;
        const index = options.indexOf(document.activeElement);
        const next = event.key === 'Home' ? 0 : event.key === 'End' ? options.length - 1 : (index + (event.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length;
        options[next].focus();
    }
});
document.addEventListener('click', event => {
    if (!event.target.closest('.app-select-btn, #grade-subject-menu')) closeAppSelect();
});
document.addEventListener('scroll', event => {
    if (!appSelectMenu.contains(event.target)) closeAppSelect();
}, true);
window.addEventListener('resize', () => closeAppSelect());

// 안내 문구의 target 으로 해당 화면을 연다 (배정 실패 창, 배정 검증 카드가 함께 쓴다).
const GO_TARGET_LABELS = {'tab-config': '기초 설정 확인', 'tab-teachers': '감독 명단 확인', 'tab-absences': '배정 제외 확인', 'tab-result': '배정 결과 보기', rules: '배정 규칙 확인'};
const GO_TARGET_BTN = 'mt-2 px-3 py-1.5 border border-line bg-surface-0 rounded-lg text-[12px] font-bold hover:bg-surface-100';
window.goToTarget = function(target) {
    if (target === 'rules') openRulesModal();
    else showTab(target);
};

window.closeAssignmentFailure = function() {
    document.getElementById('assignment-failure-modal').classList.add('hidden');
    document.querySelector('#sidebar-nav [data-action="run"]')?.focus();
};

window.openAssignmentFailure = function(result) {
    closeAppSelect();
    const failure = result.failure || {
        summary: result.error_type === 'CONNECTION' ? '배정 실행 중 프로그램과의 통신이 중단되었거나 응답 처리에 실패했습니다.' : '배정 처리 중 예기치 않은 오류가 발생했습니다.',
        reasons: [{message: result.error || '상세 오류 정보가 없습니다.',
                   action: '입력한 시험 일정·학년·과목과 감독 명단을 확인한 뒤 다시 실행하세요. 같은 오류가 반복되면 데이터를 저장하고 프로그램을 다시 실행한 뒤, 아래 오류 내용을 전달해 주세요.', target: 'tab-config'}]
    };
    const summary = document.getElementById('assignment-failure-summary');
    summary.textContent = failure.cause || failure.summary;
    if (failure.empty?.length) {   // 빈 자리마다 '날짜 교시 / 자리' 배지를 붙인다
        summary.className = 'failure-cause failure-cause-empty';
        const slots = document.createElement('div');
        slots.className = 'failure-slots';
        failure.empty.forEach(({when, slot}) => {
            const badge = document.createElement('div');
            badge.className = 'failure-slot';
            const time = document.createElement('span');
            const place = document.createElement('b');
            time.textContent = when;
            place.textContent = slot;
            badge.append(time, place);
            slots.appendChild(badge);
        });
        summary.appendChild(slots);
    } else summary.className = 'failure-cause';
    const container = document.getElementById('assignment-failure-reasons');
    container.replaceChildren();
    // step 이 빈 글자인 항목은 원인 칸에 이미 나온 내용이다.
    // 번호를 매기면 추천 순서로 오해할 수 있어 점으로 표시한다.
    (failure.reasons || []).filter(reason => reason.step !== '').forEach(reason => {
        const row = document.createElement('div');
        row.className = 'failure-step';
        const text = document.createElement('span');
        const dot = document.createElement('span');
        dot.className = 'failure-step-dot';
        text.append(dot, reason.step || reason.message);
        row.appendChild(text);
        if (GO_TARGET_LABELS[reason.target]) {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'failure-step-go';
            button.innerHTML = `${GO_TARGET_LABELS[reason.target].replace(' 확인', '')}${icon('chevron-down', '')}`;
            button.onclick = () => { closeAssignmentFailure(); goToTarget(reason.target); };
            row.appendChild(button);
        }
        container.appendChild(row);
    });
    const modal = document.getElementById('assignment-failure-modal');
    modal.classList.remove('hidden');
    modal.focus();
};

document.getElementById('assignment-failure-modal').addEventListener('keydown', event => {
    event.stopPropagation();
    if (event.key === 'Escape') { event.preventDefault(); closeAssignmentFailure(); }
    else if (event.key === 'Tab') {
        const modal = event.currentTarget;
        const buttons = [...modal.querySelectorAll('button:not(:disabled)')];
        const first = buttons[0], last = buttons[buttons.length - 1];
        if (event.shiftKey && (document.activeElement === first || document.activeElement === modal)) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && (document.activeElement === last || document.activeElement === modal)) { event.preventDefault(); first.focus(); }
    }
});

// 두 표에 같은 정수 단위 열 너비를 적용해 확대 배율/colspan의 서로 다른 반올림을 피한다.
// 빈 표는 화면 높이에 맞춰 실제 빈 셀을 채운다. 창 크기를 바꿔도 행 높이는 일정하게 유지한다.
function syncEmptyTable(scroll, table) {
    const first = table.tBodies[0]?.rows[0];
    const empty = !!first?.hasAttribute('data-empty-row');
    scroll.classList.toggle('empty-table-scroll', empty);
    if (!empty) {
        table.style.removeProperty('height');
        table.style.removeProperty('--empty-row-height');
        return;
    }
    const height = scroll.clientHeight;
    if (!height) return;
    const rows = Math.max(1, Math.floor(height / 40));
    if (table.tBodies[0].rows.length !== rows) {
        table.tBodies[0].innerHTML = emptyTableRows(first.cells.length, rows);
    }
    table.style.height = `${height}px`;
    table.style.setProperty('--empty-row-height', `${height / rows}px`);
}

const splitTableWidths = new WeakMap();
function syncSplitTableHeader(scroll, header, viewport = null) {
    const bodyTable = scroll.querySelector('table');
    const headerTable = header.querySelector('table');
    if (!bodyTable || !headerTable || !scroll.clientWidth) return;
    syncEmptyTable(scroll, bodyTable);
    bodyTable.classList.remove('split-grid-body');
    [bodyTable, headerTable].forEach(table => {
        table.classList.add('aligned-table');
        table.querySelectorAll('.border-r-2').forEach(cell => cell.classList.add('border-thick'));
        table.querySelectorAll('.border-edge').forEach(cell => {
            cell.previousElementSibling?.classList.add('border-thick');
            cell.classList.remove('border-edge');
        });
    });
    const columns = [...bodyTable.querySelector('colgroup').children];
    // 날짜/감독 열을 다시 만들면 이전 열의 너비 캐시도 폐기한다.
    if (splitTableWidths.get(bodyTable)?.columns[0] !== columns[0]) {
        splitTableWidths.set(bodyTable, { columns, widths: columns.map(col => col.style.width) });
    }
    const originalWidths = splitTableWidths.get(bodyTable).widths;
    bodyTable.style.width = '100%';
    columns.forEach((column, index) => column.style.width = originalWidths[index]);
    const zoom = parseFloat(document.documentElement.style.zoom) || 1;
    let width = Math.floor(bodyTable.getBoundingClientRect().width / zoom);
    const widths = columns.map(column => Math.floor(column.getBoundingClientRect().width / zoom));
    const flexibleColumns = columns.map((column, index) => !originalWidths[index] && !column.className.trim() && widths[index] > 0 ? index : -1).filter(index => index >= 0);
    if (flexibleColumns.length > 1) {
        const periodWidth = Math.min(...flexibleColumns.map(index => widths[index]));
        flexibleColumns.forEach(index => widths[index] = periodWidth);
    }

    const spareColumn = originalWidths.findLastIndex((value, index) => parseFloat(value) >= 80 && widths[index] > 0);
    const spare = width - widths.reduce((sum, value) => sum + value, 0);
    widths[spareColumn >= 0 ? spareColumn : widths.length - 1] += spare;
    if (header.id === 'teacher-list-header' && flexibleColumns.length === 1) {
        // 모든 감독 열을 쓰는 좁은 창에서도 참고사항 칸이 0px로 붕괴하지 않게 한다.
        const notes = flexibleColumns[0];
        const extra = Math.max(0, 80 - widths[notes]);
        widths[notes] += extra;
        width += extra;
    }
    bodyTable.style.width = headerTable.style.width = `${width}px`;
    headerTable.style.minWidth = `${width}px`;
    const headerColumns = [...headerTable.querySelector('colgroup').children];
    columns.forEach((column, index) => {
        column.style.width = headerColumns[index].style.width = `${widths[index]}px`;
    });
    headerTable.classList.add('grid-table-header');
    const head = headerTable.tHead;
    const gridColumns = columns.map(column => `${column.getBoundingClientRect().width / zoom}px`).join(' ');
    head.style.gridTemplateColumns = gridColumns;
    headerTable.style.width = headerTable.style.minWidth = `${bodyTable.getBoundingClientRect().width / zoom}px`;
    if (!head.dataset.gridPlaced) {
        const occupied = [];
        [...head.rows].forEach((row, rowIndex) => {
            occupied[rowIndex] ||= new Set();
            let columnIndex = 0;
            [...row.cells].forEach(cell => {
                while (occupied[rowIndex].has(columnIndex)) columnIndex++;
                cell.style.gridColumn = `${columnIndex + 1} / span ${cell.colSpan}`;
                cell.style.gridRow = `${rowIndex + 1} / span ${cell.rowSpan}`;
                for (let rowOffset = 1; rowOffset < cell.rowSpan; rowOffset++) {
                    occupied[rowIndex + rowOffset] ||= new Set();
                    for (let offset = 0; offset < cell.colSpan; offset++) occupied[rowIndex + rowOffset].add(columnIndex + offset);
                }
                columnIndex += cell.colSpan;
            });
        });
        head.dataset.gridPlaced = 'true';
    }
    header.style.paddingRight = `${scroll.offsetWidth - scroll.clientWidth}px`;
    if (header.id === 'teacher-list-header' || header.id === 'absence-table-header' || header.classList.contains('result-table-header')) {
        // 같은 좌표라도 table 셀과 grid 셀은 소수 배율에서 선을 다르게 그린다.
        // 본문도 헤더와 동일한 grid 트랙을 사용해 두 렌더링 방식을 통일한다.
        bodyTable.style.setProperty('--split-columns', gridColumns);
        bodyTable.classList.add('split-grid-body');
        const visibleColumns = columns.map((column, index) => column.classList.contains('hidden') ? -1 : index + 1).filter(index => index > 0);
        bodyTable.querySelectorAll('tbody tr').forEach(row => [...row.cells].forEach((cell, index) => {
            cell.style.gridColumn = cell.colSpan > 1 ? '1 / -1' : String(visibleColumns[index]);
        }));
        if (header.id === 'teacher-list-header') header.scrollLeft = scroll.scrollLeft;
    }
    if (viewport) viewport.scrollLeft = scroll.scrollLeft;
}
