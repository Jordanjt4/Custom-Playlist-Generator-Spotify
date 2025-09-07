const studyElement = document.getElementById('study-tags');
const breakElement = document.getElementById('break-tags');

var tagify1 = new Tagify(studyElement, {
    whitelist: ['foo', 'bar', 'baz'],
    focusable: false,
    dropdown: {
        position: 'input',
        enabled: -1 // always opens dropdown when input gets focus
    }
})

var tagify2 = new Tagify(breakElement, {
    whitelist: ['foo', 'bar', 'baz'],
    focusable: false,
    dropdown: {
        position: 'input',
        enabled: -1 // always opens dropdown when input gets focus
    }
})