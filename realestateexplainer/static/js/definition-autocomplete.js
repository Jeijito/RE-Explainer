// Container name autocomplete for definition textareas
// Allows typing /containerName/ syntax with dropdown suggestions

const ContainerAutocomplete = {
    containers: [],
    currentSuggestion: -1,
    suggestionsElement: null,
    currentTextarea: null,
    cursorPosition: 0,

    init: function(containerNames) {
        this.containers = containerNames;
        this.setupTextareas();
    },

    setupTextareas: function() {
        const textareas = document.querySelectorAll('[data-autocomplete="definition"]');
        textareas.forEach(textarea => {
            textarea.addEventListener('keydown', (e) => this.handleKeydown(e, textarea));
            textarea.addEventListener('keyup', (e) => this.handleKeyup(e, textarea));
            textarea.addEventListener('click', () => {
                this.currentTextarea = textarea;
                this.cursorPosition = textarea.selectionStart;
            });
        });
    },

    getCurrentContainerRef: function(textarea) {
        const text = textarea.value;
        const cursorPos = textarea.selectionStart;
        
        const beforeCursor = text.substring(0, cursorPos);
        const lastStart = beforeCursor.lastIndexOf('/*');
        
        if (lastStart === -1) {
            return null;
        }
        
        // Check if there is already a closing */ after the pattern
        const afterStart = text.substring(lastStart);
        const closePos = afterStart.indexOf('*/');
        if (closePos !== -1 && closePos < cursorPos - lastStart) {
            return null;
        }
        
        // Get the current word being typed
        const currentWord = text.substring(lastStart + 2, cursorPos).trim();
        return { word: currentWord, startPos: lastStart };
    },

    getMatches: function(word) {
        if (!word || word.length === 0) return this.containers;
        
        const lowerWord = word.toLowerCase();
        return this.containers.filter(container => 
            container.toLowerCase().includes(lowerWord)
        );
    },

    showSuggestions: function(textarea, matches) {
        this.hideSuggestions();
        
        if (matches.length === 0) {
            return;
        }
        
        const suggestionsBox = document.createElement('div');
        suggestionsBox.className = 'container-autocomplete-suggestions';
        suggestionsBox.setAttribute('data-for', textarea.id || 'def_definition');
        
        const rect = textarea.getBoundingClientRect();
        suggestionsBox.style.position = 'fixed';
        suggestionsBox.style.top = (rect.bottom + 5) + 'px';
        suggestionsBox.style.left = rect.left + 'px';
        suggestionsBox.style.width = rect.width + 'px';
        
        matches.forEach((match, index) => {
            const item = document.createElement('div');
            item.className = 'autocomplete-item';
            item.textContent = match;
            item.dataset.index = index;
            
            item.addEventListener('click', () => {
                this.selectSuggestion(textarea, match);
            });
            
            item.addEventListener('mouseenter', () => {
                this.currentSuggestion = index;
                this.highlightSuggestion();
            });
            
            suggestionsBox.appendChild(item);
        });
        
        document.body.appendChild(suggestionsBox);
        this.suggestionsElement = suggestionsBox;
        this.currentSuggestion = 0;
        this.highlightSuggestion();
    },

    highlightSuggestion: function() {
        if (!this.suggestionsElement) return;
        
        const items = this.suggestionsElement.querySelectorAll('.autocomplete-item');
        items.forEach((item, index) => {
            if (index === this.currentSuggestion) {
                item.classList.add('active');
            } else {
                item.classList.remove('active');
            }
        });
        
        // Scroll the suggestions box to show the selected item
        const selectedItem = items[this.currentSuggestion];
        if (selectedItem) {
            const itemTop = selectedItem.offsetTop;
            const itemHeight = selectedItem.offsetHeight;
            const boxScrollTop = this.suggestionsElement.scrollTop;
            const boxHeight = this.suggestionsElement.clientHeight;
            
            // If item is above visible area, scroll up
            if (itemTop < boxScrollTop) {
                this.suggestionsElement.scrollTop = itemTop;
            }
            // If item is below visible area, scroll down
            else if (itemTop + itemHeight > boxScrollTop + boxHeight) {
                this.suggestionsElement.scrollTop = itemTop + itemHeight - boxHeight;
            }
        }
    },

    hideSuggestions: function() {
        if (this.suggestionsElement) {
            this.suggestionsElement.remove();
            this.suggestionsElement = null;
        }
        this.currentSuggestion = -1;
    },

    selectSuggestion: function(textarea, containerName) {
        const text = textarea.value;
        const cursorPos = textarea.selectionStart;
        const beforeCursor = text.substring(0, cursorPos);
        const lastStart = beforeCursor.lastIndexOf('/*');
        
        if (lastStart === -1) return;
        
        const startPat = '/*';
        const endPat = '*/';
        const newText = text.substring(0, lastStart) + 
                       startPat + containerName + endPat + 
                       text.substring(cursorPos);
        
        textarea.value = newText;
        
        const newCursorPos = lastStart + (startPat + containerName + endPat).length;
        textarea.selectionStart = textarea.selectionEnd = newCursorPos;
        
        this.hideSuggestions();
        textarea.focus();
    },

    handleKeydown: function(e, textarea) {
        // Check if we're in a container reference
        const ref = this.getCurrentContainerRef(textarea);
        
        if (!ref) {
            this.hideSuggestions();
            return;
        }
        
        const matches = this.getMatches(ref.word);
        if (matches.length === 0) {
            this.hideSuggestions();
            return;
        }
        
        // Only handle arrow keys if suggestions are visible
        if (!this.suggestionsElement) {
            return;
        }
        
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            this.currentSuggestion = (this.currentSuggestion + 1) % matches.length;
            this.highlightSuggestion();
            return;
        }
        
        if (e.key === 'ArrowUp') {
            e.preventDefault();
            this.currentSuggestion = (this.currentSuggestion - 1 + matches.length) % matches.length;
            this.highlightSuggestion();
            return;
        }
        
        if (e.key === 'Tab' || e.key === 'Enter') {
            if (this.suggestionsElement && this.currentSuggestion >= 0 && matches.length > 0) {
                e.preventDefault();
                this.selectSuggestion(textarea, matches[this.currentSuggestion]);
            }
        }
    },

    handleKeyup: function(e, textarea) {
        this.currentTextarea = textarea;
        this.cursorPosition = textarea.selectionStart;
        
        // Don't recalculate for arrow keys - this prevents restart
        if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
            return;
        }
        
        const ref = this.getCurrentContainerRef(textarea);
        
        if (!ref) {
            this.hideSuggestions();
            return;
        }
        
        const matches = this.getMatches(ref.word);
        this.showSuggestions(textarea, matches);
    }
};

