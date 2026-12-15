/**
 * WeKnora ↔ OnlyOffice bridge (Community Edition).
 *
 * - onTargetPositionChanged → notify host of live selection (host shows 划词工具栏)
 * - Flattened context-menu fallback (no parent submenu)
 * - BroadcastChannel ← host apply-text / forcesave → ReplaceTextSmart + save
 */
(function (window, undefined) {
  var PLUGIN_SOURCE = 'weknora-oo-plugin'
  var CHANNEL_NAME = 'weknora-oo'
  // Plain strings: OO often fails to resolve zh-CN locale keys in menus.
  var MENU = {
    opinion: { id: 'weknora-opinion', text: '写意见' },
    ask: { id: 'weknora-ask', text: 'AI 搜索' },
    explain: { id: 'weknora-explain', text: '解释' },
    rewrite: { id: 'weknora-rewrite', text: '润色' },
    extend: { id: 'weknora-extend', text: '扩写' },
    translate: { id: 'weknora-translate', text: '翻译' },
  }

  var lastSelected = ''
  var lastPosition = null
  var liveTimer = null
  var applyBusy = false

  function postToHost(payload) {
    var msg = Object.assign({ source: PLUGIN_SOURCE }, payload)
    try {
      window.top.postMessage(msg, '*')
    } catch (e) {
      try { window.parent.postMessage(msg, '*') } catch (e2) { /* ignore */ }
    }
  }

  function tryForceSave() {
    postToHost({ type: 'forcesave-started' })
    var done = false
    function finish(ok, err) {
      if (done) return
      done = true
      postToHost(ok ? { type: 'forcesave-done' } : { type: 'forcesave-failed', error: err || 'save failed' })
    }

    try {
      if (window.Asc && Asc.editor && typeof Asc.editor.asc_Save === 'function') {
        Asc.editor.asc_Save(false, true)
        finish(true)
        return
      }
    } catch (e1) { /* try next */ }

    try {
      window.Asc.plugin.executeMethod('Save', [], function () { finish(true) })
      setTimeout(function () { if (!done) finish(true) }, 800)
      return
    } catch (e2) { /* try next */ }

    try {
      window.Asc.plugin.callCommand(function () {
        if (typeof Api !== 'undefined' && typeof Api.Save === 'function') {
          Api.Save()
        }
      }, false, true, function () { finish(true) })
      setTimeout(function () { if (!done) finish(false, 'no save api') }, 1200)
    } catch (e3) {
      finish(false, String(e3 && e3.message ? e3.message : e3))
    }
  }

  function collectPosition(callback) {
    window.Asc.plugin.callCommand(function () {
      var out = {
        editorType: '',
        startPos: null,
        endPos: null,
        startPage: null,
        endPage: null,
        slideIndex: null,
        sheetName: null,
      }
      try {
        out.editorType = (typeof Asc !== 'undefined' && Asc.editor && Asc.editor.type) || ''
      } catch (e) { /* ignore */ }

      try {
        if (typeof Api !== 'undefined' && Api.GetDocument) {
          var doc = Api.GetDocument()
          if (doc && doc.GetRangeBySelect) {
            var range = doc.GetRangeBySelect()
            if (range) {
              if (range.GetStartPos) out.startPos = range.GetStartPos()
              if (range.GetEndPos) out.endPos = range.GetEndPos()
              if (range.GetStartPage) out.startPage = range.GetStartPage()
              if (range.GetEndPage) out.endPage = range.GetEndPage()
            }
          }
        }
      } catch (e) { /* word-only helpers */ }

      try {
        if (typeof Api !== 'undefined' && Api.GetPresentation) {
          var pres = Api.GetPresentation()
          if (pres && pres.GetCurSlideIndex) out.slideIndex = pres.GetCurSlideIndex()
        }
      } catch (e) { /* not a presentation */ }

      try {
        if (typeof Api !== 'undefined' && Api.GetActiveSheet) {
          var sheet = Api.GetActiveSheet()
          if (sheet && sheet.GetName) out.sheetName = sheet.GetName()
        }
      } catch (e) { /* not a spreadsheet */ }

      return out
    }, false, true, callback)
  }

  function notifyLiveSelection() {
    window.Asc.plugin.executeMethod(
      'GetSelectedText',
      [{ Numbering: false, Math: false, ParaSeparator: '\n', TableCellSeparator: '\t' }],
      function (text) {
        var selected = (text || '').trim()
        if (!selected || selected.length > 8000) {
          if (lastSelected) {
            lastSelected = ''
            lastPosition = null
            postToHost({ type: 'selection-cleared' })
          }
          return
        }
        collectPosition(function (pos) {
          lastSelected = selected
          lastPosition = pos || {}
          postToHost({
            type: 'selection-live',
            selectedText: selected,
            position: lastPosition,
            editorType: (window.Asc && window.Asc.plugin && window.Asc.plugin.info && window.Asc.plugin.info.editorType) || '',
          })
        })
      },
    )
  }

  function sendSelection(action) {
    window.Asc.plugin.executeMethod(
      'GetSelectedText',
      [{ Numbering: false, Math: false, ParaSeparator: '\n', TableCellSeparator: '\t' }],
      function (text) {
        var selected = (text || '').trim() || lastSelected
        if (!selected) {
          postToHost({ type: 'selection-empty', action: action })
          return
        }
        collectPosition(function (pos) {
          lastSelected = selected
          lastPosition = pos || lastPosition || {}
          postToHost({
            type: 'selection',
            action: action,
            selectedText: selected,
            position: lastPosition,
            editorType: (window.Asc && window.Asc.plugin && window.Asc.plugin.info && window.Asc.plugin.info.editorType) || '',
          })
        })
      },
    )
  }

  function splitParagraphs(text) {
    var normalized = String(text || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n')
    // Keep empty lines as paragraph breaks for ReplaceTextSmart.
    return normalized.split('\n')
  }

  function restoreRangeThen(position, next) {
    var start = position && position.startPos
    var end = position && position.endPos
    if (start == null || end == null || !Number.isFinite(Number(start)) || !Number.isFinite(Number(end))) {
      next(false)
      return
    }
    Asc.scope.weknoraStart = Number(start)
    Asc.scope.weknoraEnd = Number(end)
    try {
      window.Asc.plugin.callCommand(function () {
        try {
          if (typeof Api === 'undefined' || !Api.GetDocument) return false
          var doc = Api.GetDocument()
          if (!doc || !doc.GetRange) return false
          var range = doc.GetRange(Asc.scope.weknoraStart, Asc.scope.weknoraEnd)
          if (range && range.Select) {
            range.Select()
            return true
          }
        } catch (e) { /* ignore */ }
        return false
      }, false, true, function (ok) { next(!!ok) })
    } catch (e) {
      next(false)
    }
  }

  function applyText(text, position) {
    if (applyBusy) return
    var body = String(text || '')
    if (!body.trim()) {
      postToHost({ type: 'apply-failed', error: 'empty text' })
      return
    }
    applyBusy = true
    postToHost({ type: 'apply-started' })

    var paragraphs = splitParagraphs(body)
    var pos = position || lastPosition || {}

    function doReplace() {
      try {
        window.Asc.plugin.executeMethod(
          'ReplaceTextSmart',
          [paragraphs, '\t', '\n'],
          function (isDone) {
            if (!isDone) {
              // Fallback: paste over current caret/selection.
              try {
                window.Asc.plugin.executeMethod('PasteText', [body], function () {
                  finishApply(true)
                })
                setTimeout(function () { if (applyBusy) finishApply(true) }, 600)
                return
              } catch (e) {
                finishApply(false, String(e && e.message ? e.message : e))
                return
              }
            }
            finishApply(true)
          },
        )
      } catch (e2) {
        try {
          window.Asc.plugin.executeMethod('PasteText', [body], function () {
            finishApply(true)
          })
          setTimeout(function () { if (applyBusy) finishApply(true) }, 600)
        } catch (e3) {
          finishApply(false, String(e3 && e3.message ? e3.message : e3))
        }
      }
    }

    function finishApply(ok, err) {
      applyBusy = false
      if (!ok) {
        postToHost({ type: 'apply-failed', error: err || 'apply failed' })
        return
      }
      postToHost({ type: 'apply-done' })
      // Persist to storage via Document Server callback.
      setTimeout(tryForceSave, 200)
    }

    restoreRangeThen(pos, function () {
      doReplace()
    })
  }

  try {
    var channel = new BroadcastChannel(CHANNEL_NAME)
    channel.onmessage = function (event) {
      var data = event && event.data
      if (!data || data.source !== 'weknora-host') return
      if (data.type === 'forcesave') tryForceSave()
      if (data.type === 'apply-text') applyText(data.text, data.position)
      if (data.type === 'capture-selection') sendSelection(data.action || 'ask')
    }
  } catch (e) { /* BroadcastChannel unavailable */ }

  window.Asc.plugin.init = function () { /* non-visual */ }

  window.Asc.plugin.button = function () {
    this.executeCommand('close', '')
  }

  // Live selection → host floating 划词工具栏
  window.Asc.plugin.event_onTargetPositionChanged = function () {
    if (liveTimer) clearTimeout(liveTimer)
    liveTimer = setTimeout(notifyLiveSelection, 80)
  }

  // Flat context-menu fallback (no parent「发给 AI」that swallows clicks)
  window.Asc.plugin.attachEditorEvent('onContextMenuShow', function (options) {
    var kind = (options && (options.type || options.Type)) || ''
    if (String(kind).toLowerCase() !== 'selection') {
      window.Asc.plugin.executeMethod('AddContextMenuItem', [{
        guid: window.Asc.plugin.guid,
        items: [],
      }])
      return
    }

    window.Asc.plugin.executeMethod('AddContextMenuItem', [{
      guid: window.Asc.plugin.guid,
      items: [
        { id: MENU.opinion.id, text: MENU.opinion.text },
        { id: MENU.rewrite.id, text: MENU.rewrite.text },
        { id: MENU.extend.id, text: MENU.extend.text },
        { id: MENU.translate.id, text: MENU.translate.text },
        { id: MENU.explain.id, text: MENU.explain.text },
        { id: MENU.ask.id, text: MENU.ask.text },
      ],
    }])
  })

  window.Asc.plugin.attachContextMenuClickEvent(MENU.opinion.id, function () { sendSelection('opinion') })
  window.Asc.plugin.attachContextMenuClickEvent(MENU.ask.id, function () { sendSelection('ask') })
  window.Asc.plugin.attachContextMenuClickEvent(MENU.explain.id, function () { sendSelection('explain') })
  window.Asc.plugin.attachContextMenuClickEvent(MENU.rewrite.id, function () { sendSelection('rewrite') })
  window.Asc.plugin.attachContextMenuClickEvent(MENU.extend.id, function () { sendSelection('extend') })
  window.Asc.plugin.attachContextMenuClickEvent(MENU.translate.id, function () { sendSelection('translate') })
})(window, undefined)
