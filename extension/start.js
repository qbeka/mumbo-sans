// Nothing runs on a page until you click the button there.
chrome.action.onClicked.addListener((tab) => chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['page.js'] }))
