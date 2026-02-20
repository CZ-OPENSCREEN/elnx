<template>
    <q-btn-dropdown v-model="dd" v-bind="evts" @click="click">
        <slot name="menu" :events="evts"></slot>
    </q-btn-dropdown>
</template>

<script>
    import {ref} from "vue";
    import {hoverDropdown} from "@screenx/core/composables/dropdown.js";

    export default {
        setup(){
            const dd = ref(false);
            const evts = hoverDropdown(dd);
            function click(evt){
                evt.stopImmediatePropagation();
            }
            return {
                dd,
                evts,
                click
            }
        },
    }
</script>