// DOM Elements
const longUrlInput = document.getElementById('longUrl');
const shortenBtn = document.getElementById('shortenBtn');
const resultSection = document.getElementById('resultSection');
const shortUrlInput = document.getElementById('shortUrl');
const visitBtn = document.getElementById('visitBtn');
const copyBtn = document.getElementById('copyBtn');
const errorMsg = document.getElementById('errorMsg');
const copyFeedback = document.getElementById('copyFeedback');

// Event Listeners
shortenBtn.addEventListener('click', handleShorten);
longUrlInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        handleShorten();
    }
});
longUrlInput.addEventListener('input', () => {
    errorMsg.textContent = '';
});
visitBtn.addEventListener('click', handleVisit);
copyBtn.addEventListener('click', handleCopy);

// URL validation
function isValidUrl(url) {
    try {
        const urlObj = new URL(url);
        return urlObj.protocol === 'http:' || urlObj.protocol === 'https:';
    } catch {
        return false;
    }
}

// Handle URL shortening
async function handleShorten() {
    const longUrl = longUrlInput.value.trim();
    
    // Clear previous error
    errorMsg.textContent = '';
    resultSection.classList.add('hidden');
    
    // Validate input
    if (!longUrl) {
        errorMsg.textContent = 'Please enter a URL';
        return;
    }
    
    if (!isValidUrl(longUrl)) {
        errorMsg.textContent = 'Please enter a valid URL (must start with http:// or https://)';
        return;
    }
    
    // Disable button during request
    shortenBtn.disabled = true;
    const originalText = shortenBtn.querySelector('.btn-text').textContent;
    shortenBtn.querySelector('.btn-text').textContent = 'Processing...';
    
    try {
        const response = await fetch('/api/v1/shorten', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ longUrl }),
        });
        
        const data = await response.json();
        
        if (data.error) {
            errorMsg.textContent = data.error;
        } else if (data.shortUrl) {
            shortUrlInput.value = data.shortUrl;
            resultSection.classList.remove('hidden');
            
            // Scroll to result
            setTimeout(() => {
                resultSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }, 100);
        }
    } catch (error) {
        errorMsg.textContent = 'Failed to shorten URL. Please try again.';
        console.error('Error:', error);
    } finally {
        shortenBtn.disabled = false;
        shortenBtn.querySelector('.btn-text').textContent = originalText;
    }
}

// Handle visit URL
function handleVisit() {
    const shortCode = shortUrlInput.value;
    // Extract just the short code from the full URL (last part after /)
    const code = shortCode.split('/').pop();
    
    // Build URL using current origin
    const visitUrl = `${window.location.origin}/${code}`;
    window.open(visitUrl, '_blank');
}

// Handle copy to clipboard
async function handleCopy() {
    const shortUrl = shortUrlInput.value;
    
    try {
        await navigator.clipboard.writeText(shortUrl);
        
        // Show feedback
        copyFeedback.classList.remove('hidden');
        copyBtn.querySelector('.copy-text').textContent = 'Copied!';
        
        // Reset after 2 seconds
        setTimeout(() => {
            copyFeedback.classList.add('hidden');
            copyBtn.querySelector('.copy-text').textContent = 'Copy';
        }, 2000);
    } catch (error) {
        // Fallback for older browsers
        shortUrlInput.select();
        document.execCommand('copy');
        
        copyFeedback.classList.remove('hidden');
        copyBtn.querySelector('.copy-text').textContent = 'Copied!';
        
        setTimeout(() => {
            copyFeedback.classList.add('hidden');
            copyBtn.querySelector('.copy-text').textContent = 'Copy';
        }, 2000);
    }
}
