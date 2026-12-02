const copyButton = document.getElementById("copy-prompt");
const promptText = document.getElementById("start-prompt");
const copyStatus = document.getElementById("copy-status");

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(promptText.textContent);
    copyStatus.textContent = "已复制，可粘贴到 Codex。";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(promptText);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copyStatus.textContent = "已选中指令，可用系统复制命令复制。";
  }
});
