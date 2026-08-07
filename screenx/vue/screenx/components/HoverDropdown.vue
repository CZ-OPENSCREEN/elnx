<template>
    <q-btn-dropdown v-model="dd" v-bind="evts" @click="click">
        <!-- HACK: wrapper div is a workaround for https://github.com/quasarframework/quasar/issues/16167,
                   fixed in https://github.com/quasarframework/quasar/pull/18468,
                   but we can't upgrade easily as it requires using Vite or something
            TODO: remove it when on Quasar 2.23.5+ -->
        <div style="min-width: 1px">
            <slot name="menu" :events="evts"></slot>
        </div>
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
