/**
 * Live Search functionality
 * Shows dropdown with matching definitions as user types
 * Handles multiple search bars independently
 */

class LiveSearchInstance {
    constructor(inputElement, dropdownElement) {
        this.input = inputElement;
        this.dropdown = dropdownElement;
        this.container = inputElement.closest('.live-search-container');
        this.searchTimeout = null;
        
        this.input.addEventListener('input', (e) => this.handleInput(e));
        this.input.addEventListener('keydown', (e) => this.handleKeydown(e));
        document.addEventListener('click', (e) => this.handleDocumentClick(e));
    }
    
    handleInput(e) {
        const query = e.target.value.trim();
        
        // Clear existing timeout
        clearTimeout(this.searchTimeout);
        
        // Hide dropdown if query is empty
        if (!query || query.length < 2) {
            this.dropdown.innerHTML = '';
            this.dropdown.style.display = 'none';
            return;
        }
        
        // Debounce the search
        this.searchTimeout = setTimeout(() => {
            this.search(query);
        }, 300);
    }
    
    handleKeydown(e) {
        if (e.key === 'Escape') {
            this.dropdown.style.display = 'none';
        }
    }
    
    handleDocumentClick(e) {
        // Close dropdown if clicking outside this specific search container
        if (!e.target.closest(this.container)) {
            this.dropdown.style.display = 'none';
        }
    }
    
    async search(query) {
        try {
            const response = await fetch(`/api/search/?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            
            this.displayResults(data.results, query);
        } catch (error) {
            // Search failed silently
        }
    }
    
    displayResults(results, query) {
        
        if (!results.length) {
            this.dropdown.innerHTML = '<div class="no-results">No results found</div>';
            this.dropdown.style.display = 'block';
            return;
        }
        
        let html = '';
        
        results.forEach(result => {
            const title = this.highlightMatch(result.title, query);
            const description = this.highlightMatch(result.description || '', query);
            
            const url = String(result.url || '');
            const safeUrl = url.startsWith('/') ? this.escapeHtml(url) : '#';
            
            html += `
                <a href="${safeUrl}" class="search-result">
                    <div class="search-result-title">${title}</div>
                    ${description ? `<div class="search-result-container">${description}</div>` : ''}
                </a>
            `;
        });
        
        this.dropdown.innerHTML = html;
        this.dropdown.style.display = 'block';
    }
    
    escapeHtml(s) {
        return String(s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }
    
    highlightMatch(text, query) {
        const safeQuery = this.escapeHtml(query).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        const regex = new RegExp(`(${safeQuery})`, 'gi');
        return this.escapeHtml(text).replace(regex, '<strong>$1</strong>');
    }
}

// Initialize all search bars on the page
function initLiveSearch() {
    const searchContainers = document.querySelectorAll('.live-search-container');
    
    searchContainers.forEach(container => {
        const input = container.querySelector('input[type="text"]');
        const dropdown = container.querySelector('[id$="dropdown"]');
        
        if (input && dropdown) {
            new LiveSearchInstance(input, dropdown);
        }
    });
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLiveSearch);
} else {
    // DOM is already loaded
    initLiveSearch();
}
