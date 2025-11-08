// Force show download buttons after processing
console.log('🔧 Forcing download buttons to show...');

// Wait for page to load then show downloads
setTimeout(() => {
    const downloadSection = document.getElementById('downloadSection');
    const statusTitle = document.getElementById('statusTitle');
    const statusText = document.getElementById('statusText');
    
    if (downloadSection) {
        downloadSection.style.display = 'block';
        statusTitle.textContent = '✅ Processing Complete';
        statusText.textContent = '🎉 Your Vietnamese karaoke is ready for download!';
        
        console.log('✅ Download buttons are now visible!');
        
        // Add a notification
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed; top: 20px; right: 20px; z-index: 10000;
            background: linear-gradient(135deg, #10b981, #059669);
            color: white; padding: 15px 25px; border-radius: 12px;
            box-shadow: 0 8px 30px rgba(0,0,0,0.3);
            font-family: system-ui; font-weight: 500; max-width: 350px;
        `;
        notification.innerHTML = '📥 Download buttons are now visible below!';
        document.body.appendChild(notification);
        
        setTimeout(() => notification.remove(), 4000);
    }
}, 1000);