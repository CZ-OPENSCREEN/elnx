import { rest } from "lodash";
import {ref, onMounted, onUnmounted} from "vue";

export function useRelativeTime() {
    const timerRef = ref(0)
    let timer
    let defaultInterval = 60
    let interval = defaultInterval

    function tick() {
        timerRef.value = Date.now()
        timer = setTimeout(tick, interval * 1000)
        interval = defaultInterval
    }

    function lowerInterval(newInt) {
        if (newInt < interval) {
            interval = newInt
            clearTimeout(timer)
            setTimeout(tick, interval * 1000)
        }
    }

    /** Returns relatively formatted time like 5 seconds ago, 4.5 minutes ago, 3.2 days ago. Falls back to ISO date for more than a month
      * Currently works only in the past.
      * Works reactively, i.e. updates automatically as time passes.
      * @param {Date | number} date */
    function relativeTime(date) {
        if (!date) return "";
        if (date instanceof Date) {
            date = date.getTime()
        }
        timerRef.value
        const s = (Date.now() - date) / 1000
        if (s < 60) {
            lowerInterval(1)
            return s <  5 ? "<5 seconds ago" :
                   s < 10 ? "<10 seconds ago" :
                   s < 30 ? "<30 seconds ago" :
                            "<1 minute ago"
        }
        const m = s / 60
        if(m < 60) {
            lowerInterval(6)
            return `${m.toFixed(1)} minutes ago`
        }
        const h = m / 60
        if(h < 24) {
            return `${h.toFixed(1)} hours ago`
        }
        const d = h / 24
        if(d < 28) {
            return `${d.toFixed(1)} days ago`
        }
        return new Date(date).toLocaleDateString('sv')
    }

    onMounted(() => { tick() })
    onUnmounted(() => { clearTimeout(timer); timer = undefined })

    return {relativeTime}
}
