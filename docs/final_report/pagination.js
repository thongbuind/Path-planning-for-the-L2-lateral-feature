(() => {
  let nextFragmentId = 0;
  const sheets = (root) => [...root.querySelectorAll(":scope > .sheet")];
  const content = (sheet) => sheet.querySelector(":scope > .page-body");
  const fits = (body) => body.scrollHeight <= body.clientHeight + 1;
  const headingSelector = "h1, h2, h3, h4, h5, h6";

  function collapse(root) {
    const originals = new Map();
    let start;
    for (const sheet of sheets(root)) {
      const body = content(sheet);
      if (!body) continue;
      if (!sheet.hasAttribute("data-continuation")) start = body;

      for (const block of [...body.children]) {
        const key = block.dataset.flowFragment;
        const original = originals.get(key);
        if (original) {
          if (block.matches("table")) {
            original.tBodies[0].append(...block.tBodies[0].rows);
          } else {
            original.append(...block.childNodes);
          }
          block.remove();
        } else {
          if (key) originals.set(key, block);
          if (block.hasAttribute("data-flow-auto-start")) {
            block.removeAttribute("start");
            delete block.dataset.flowAutoStart;
          }
          if (start !== body) start.append(block);
        }
      }

      if (start !== body) sheet.remove();
      sheet.classList.remove("is-paginated");
      delete sheet.dataset.oversize;
    }
  }

  function logicalHtml(root) {
    collapse(root);
    root.querySelectorAll("[data-flow-fragment]").forEach((block) => {
      delete block.dataset.flowFragment;
    });
  }

  function textPoint(block, offset) {
    const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (offset <= node.length) return [node, offset];
      offset -= node.length;
    }
    return [block, block.childNodes.length];
  }

  function fragments(block, root) {
    const key = block.dataset.flowFragment;
    return key ? [...root.querySelectorAll(`[data-flow-fragment="${key}"]`)] : [block];
  }

  function savePoint(root, node, offset) {
    const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    const block = element?.closest(".page-body > p");
    if (!block) return () => node.isConnected ? [node, offset] : null;
    const parts = fragments(block, root);
    const range = document.createRange();
    range.selectNodeContents(block);
    range.setEnd(node, offset);
    const previous = parts.slice(0, parts.indexOf(block));
    const position = previous.reduce((sum, part) => sum + part.textContent.length, range.toString().length);
    const startsAtBreak = previous.length > 0 && range.toString().length === 0;

    return () => {
      const current = fragments(parts[0], root);
      let remaining = position;
      for (const part of current) {
        const length = part.textContent.length;
        if (remaining < length || (remaining === length && !startsAtBreak) || part === current.at(-1)) {
          return textPoint(part, remaining);
        }
        remaining -= length;
      }
      return null;
    };
  }

  function preserveSelection(root) {
    const selection = window.getSelection();
    if (!document.activeElement?.isContentEditable || !selection?.anchorNode ||
        !root.contains(selection.anchorNode) || !root.contains(selection.focusNode)) {
      return () => {};
    }
    const anchor = savePoint(root, selection.anchorNode, selection.anchorOffset);
    const focus = savePoint(root, selection.focusNode, selection.focusOffset);
    return () => {
      const start = anchor();
      const end = focus();
      if (!start || !end) return;
      const element = start[0].nodeType === Node.ELEMENT_NODE ? start[0] : start[0].parentElement;
      element?.closest('[contenteditable="true"]')?.focus({ preventScroll: true });
      selection.setBaseAndExtent(...start, ...end);
    };
  }

  function caretTop(root) {
    const active = document.activeElement;
    const selection = window.getSelection();
    if (!active?.isContentEditable || !root.contains(active) || !active.contains(selection?.focusNode)) {
      return null;
    }
    const caret = document.createRange();
    caret.setStart(selection.focusNode, selection.focusOffset);
    caret.collapse(true);
    return (caret.getClientRects()[0] ?? active.getBoundingClientRect()).top;
  }

  function visibleCaretTop(root) {
    const top = caretTop(root);
    return top !== null && top >= 0 && top < window.innerHeight ? top : null;
  }

  function paragraphBreak(paragraph, body, followsHeading) {
    const text = paragraph.textContent;
    if (!text.trim()) return null;
    const probe = paragraph.cloneNode(false);
    probe.removeAttribute("id");
    body.append(probe);
    const range = document.createRange();
    range.selectNodeContents(paragraph);
    const lineHeight = parseFloat(getComputedStyle(probe).lineHeight);
    const countLines = () => Math.round(probe.offsetHeight / lineHeight);

    if (followsHeading) {
      probe.replaceChildren(range.cloneContents());
      if (countLines() <= 5) {
        probe.remove();
        return null;
      }
    }

    let low = 1;
    let high = text.length - 1;
    let best = 0;

    while (low <= high) {
      const middle = Math.floor((low + high) / 2);
      range.setEnd(...textPoint(paragraph, middle));
      probe.replaceChildren(range.cloneContents());
      if (fits(body)) {
        best = middle;
        low = middle + 1;
      } else {
        high = middle - 1;
      }
    }
    const blank = text.slice(0, best).search(/\s+\S*$/);
    const boundary = /\s/.test(text[best] || "") ? best : blank + 1;
    if (boundary <= 0) {
      probe.remove();
      return null;
    }

    const point = textPoint(paragraph, boundary);
    range.setEnd(...point);
    probe.replaceChildren(range.cloneContents());
    const keepStart = fits(body) && countLines() >= (followsHeading ? 3 : 2);
    range.selectNodeContents(paragraph);
    range.setStart(...point);
    probe.replaceChildren(range.cloneContents());
    const keepEnd = countLines() >= 2;
    probe.remove();
    return keepStart && keepEnd ? range : null;
  }

  function setFragmentId(block) {
    block.dataset.flowFragment ||= String(++nextFragmentId);
  }

  function paginateSection(first) {
    let sheet = first;
    let body = content(sheet);
    const blocks = [...body.children];
    const footer = first.querySelector(":scope > .page-footer");
    sheet.classList.add("is-paginated");

    function nextPage() {
      const page = document.createElement("section");
      page.className = first.className;
      page.dataset.continuation = "";
      const nextBody = document.createElement("div");
      nextBody.className = body.className;
      page.append(nextBody);
      if (footer) {
        const copy = footer.cloneNode(true);
        copy.querySelectorAll("[data-editable]").forEach((el) => {
          el.removeAttribute("data-editable");
          el.removeAttribute("contenteditable");
          el.removeAttribute("spellcheck");
        });
        page.append(copy);
      }
      sheet.after(page);
      sheet = page;
      body = nextBody;
    }

    function nextPageWithHeadings() {
      const headings = [];
      let block = body.lastElementChild;
      while (block?.matches(headingSelector)) {
        headings.unshift(block);
        block = block.previousElementSibling;
      }
      nextPage();
      if (block) body.append(...headings);
    }

    function paginateList(list) {
      const items = [...list.children];
      const ordered = list.matches("ol");
      const reversed = ordered && list.reversed;
      if (reversed && !list.hasAttribute("start")) {
        list.dataset.flowAutoStart = "";
        list.start = items.length;
      }
      let number = ordered ? list.start : 0;
      let part = list;
      list.replaceChildren();
      body.append(list);

      for (const item of items) {
        if (ordered && item.hasAttribute("value")) number = item.value;
        part.append(item);
        if (!fits(body)) {
          item.remove();
          if (part.children.length) {
            setFragmentId(list);
            part = list.cloneNode(false);
            part.removeAttribute("id");
            delete part.dataset.flowAutoStart;
            if (ordered) part.start = number;
            nextPage();
          } else if (body.children.length > 1) {
            part.remove();
            nextPageWithHeadings();
          }
          body.append(part);
          part.append(item);
          if (!fits(body)) sheet.dataset.oversize = "";
        }
        number += reversed ? -1 : 1;
      }
    }

    body.replaceChildren();
    for (const block of blocks) {
      if (sheet.hasAttribute("data-oversize")) nextPage();
      body.append(block);
      if (fits(body)) continue;
      block.remove();

      if (block.matches("ul, ol") && block.children.length > 1) {
        paginateList(block);
        continue;
      }

      if (block.matches("table") && block.tBodies.length === 1 && !block.tFoot &&
          block.tBodies[0].rows.length > 1 && !block.querySelector("tbody [rowspan]")) {
        const originalRows = block.tBodies[0];
        const rows = [...originalRows.rows];
        originalRows.replaceChildren();
        let table = block;
        let rowGroup = originalRows;
        body.append(table);
        for (const row of rows) {
          rowGroup.append(row);
          if (fits(body)) continue;
          row.remove();

          if (rowGroup.rows.length) {
            const previousGroup = rowGroup;
            const lastRow = previousGroup.rows[previousGroup.rows.length - 1];
            const canBalanceLastRow = row === rows.at(-1) && previousGroup.rows.length > 2 &&
              lastRow.getBoundingClientRect().height <= body.getBoundingClientRect().height * 0.12;
            setFragmentId(block);
            table = block.cloneNode(false);
            table.removeAttribute("id");
            for (const heading of block.querySelectorAll(":scope > colgroup, :scope > thead")) {
              const copy = heading.cloneNode(true);
              copy.querySelectorAll("[data-editable]").forEach((el) => {
                el.removeAttribute("data-editable");
                el.removeAttribute("contenteditable");
                el.removeAttribute("spellcheck");
              });
              table.append(copy);
            }
            rowGroup = originalRows.cloneNode(false);
            table.append(rowGroup);
            nextPage();
            body.append(table);
            if (canBalanceLastRow) {
              rowGroup.append(lastRow, row);
              if (!fits(body)) previousGroup.append(lastRow);
            }
          } else if (body.children.length > 1) {
            table.remove();
            nextPageWithHeadings();
            body.append(table);
          }
          rowGroup.append(row);
          if (!fits(body)) sheet.dataset.oversize = "";
        }
        continue;
      }

      let part = block;
      while (true) {
        const followsHeading = body.lastElementChild?.matches(headingSelector);
        const range = part.matches("p") ? paragraphBreak(part, body, followsHeading) : null;
        if (range) {
          setFragmentId(part);
          const remainder = part.cloneNode(false);
          remainder.removeAttribute("id");
          remainder.append(range.extractContents());
          body.append(part);
          nextPage();
          part = remainder;
        } else if (body.children.length) {
          nextPageWithHeadings();
        } else {
          body.append(part);
          sheet.dataset.oversize = "";
          break;
        }
        body.append(part);
        if (fits(body)) break;
        part.remove();
      }
    }
  }

  function paginate(root, editViewport) {
    const scrollX = window.scrollX;
    const scrollY = window.scrollY;
    let oldCaretTop = visibleCaretTop(root);
    if (oldCaretTop === null && editViewport?.scrollY === scrollY &&
        editViewport.active === document.activeElement) {
      oldCaretTop = editViewport.caretTop;
    }
    const restoreSelection = preserveSelection(root);
    collapse(root);
    for (const sheet of sheets(root)) {
      if (content(sheet) && !sheet.hasAttribute("data-fixed-page")) paginateSection(sheet);
    }
    sheets(root).forEach((sheet, index) => {
      const number = index + 1;
      sheet.dataset.page = number;
      const footer = sheet.querySelector(":scope > .page-footer > :last-child");
      const label = `Trang ${number}`;
      if (footer && /^Trang \d+$/.test(footer.textContent.trim()) && footer.textContent !== label) {
        footer.textContent = label;
      }
    });
    root.querySelectorAll("[data-toc-target]").forEach((entry) => {
      const target = document.getElementById(entry.dataset.tocTarget);
      const number = target?.closest(".sheet")?.dataset.page || "";
      if (entry.textContent !== number) entry.textContent = number;
    });
    restoreSelection();
    const newCaretTop = oldCaretTop === null ? null : caretTop(root);
    const top = newCaretTop === null ? scrollY : window.scrollY + newCaretTop - oldCaretTop;
    if (window.scrollX !== scrollX || Math.abs(window.scrollY - top) > 0.5) {
      window.scrollTo({ left: scrollX, top, behavior: "instant" });
    }
  }

  function needsPagination(target) {
    const sheet = target.closest(".sheet--content");
    const body = sheet && content(sheet);
    return body && (
      sheet.hasAttribute("data-continuation") ||
      sheet.hasAttribute("data-oversize") ||
      sheet.nextElementSibling?.hasAttribute("data-continuation") ||
      !fits(body)
    );
  }

  window.reportPagination = { logicalHtml, needsPagination, paginate, visibleCaretTop };
})();
