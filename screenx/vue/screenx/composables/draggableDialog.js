export default function(dialog, targetSelector=".q-card", handleSelector=".q-toolbar"){
    let target, nodeDragg, originalStyles, bcr;

    function onDrag(e){
        const nl = parseInt(originalStyles.left) + e.movementX;
        const nt = parseInt(originalStyles.top) + e.movementY;

        target.style.left = `${Math.min(Math.max(nl, -bcr.x),  window.innerWidth - bcr.width - bcr.x)}px`;
        target.style.top = `${Math.min(Math.max(nt, -bcr.y),  window.innerHeight - bcr.height - bcr.y)}px`;
    }

    function onLetGo(){
        document.removeEventListener("mousemove", onDrag);
        document.removeEventListener("mouseup", onLetGo);
    }

    function onGrab(){
        document.addEventListener("mousemove", onDrag);
        document.addEventListener("mouseup", onLetGo);
    }

    function onShow(evt){
        const dialogElement = dialog.value.contentEl;
        target = dialogElement.querySelector(targetSelector);
        originalStyles = window.getComputedStyle(target);
        bcr = target.getBoundingClientRect();
        nodeDragg = target.querySelector(handleSelector);
        nodeDragg.addEventListener("mousedown", onGrab);
    }

    function onHide(){
        document.removeEventListener("mousemove", onDrag);
        document.removeEventListener("mouseup", onLetGo);
        nodeDragg.removeEventListener("mousedown", onGrab);
    }

    return {
        dialogProps: {
            onShow, onHide
        }
    }
}