<template>
    <q-drawer ref="drawer"
              v-model="open"
              bordered
              class="bg-grey-2 relative-position"
              :width="width"
              :overlay="overlay"
              behavior="desktop"
              style="padding-bottom: 5rem;"
              :side="side" >
        <div class="drawer-resize" :class="side == 'right' ? 'drawer-resize-right' : 'drawer-resize-left'"
             v-touch-pan.horizontal.prevent.mouse="resize" />
        <slot></slot>
    </q-drawer>

    <q-btn v-if="fab"
           class="ld-fab"
           :class="{'opacity-05': open}"
           direction="right"
           :color="open ? 'sx-black' : 'sx-dark-green'"
           icon="sym_o_tune"
           :aria-label="open ? 'Hide filters' : 'Show filters'"
           @click="open = !open">
        <q-tooltip v-if="open">
            Hide filters
        </q-tooltip>
        <q-tooltip v-else>
            Show filters
        </q-tooltip>
    </q-btn>
</template>

<style scoped>
    .drawer-resize{
        position: fixed;
        width: 8px;
        height: 100%;
        z-index: 1000;
        cursor: ew-resize;
    }

    .drawer-resize-left{
        right: -4px;
    }

    .drawer-resize-right{
        left: -4px;
    }

    .ld-fab{
        font-size: 1.5rem;
        position: fixed;
        left: 1.5rem;
        bottom: 1.5rem;
        z-index: 3001;
        transition: opacity .5s;
    }
</style>

<script setup>
    import {ref, defineModel} from "vue";

    const props = defineProps({
        side: { type: String, default: "left" },
        startWidth: { type: Number, default: 350 },
        minWidth: { type: Number, default: 200 },
        overlay: { type: Boolean, default: false },
        fab: { type: Boolean, default: false },
    })
    const maxWidth = 800

    const open = defineModel()

    const width = ref(props.startWidth)
    const drawer = ref(null)

    function resize(evt){
        let nv
        if (props.side == "right") {
            nv = window.innerWidth - evt.position.left
        }
        else {
            const rect = drawer.value?.$el?.getBoundingClientRect()
            nv = evt.position.left - (rect ? rect.left : 0)
        }
        width.value = Math.max(Math.min(nv, maxWidth), props.minWidth)
    }
</script>
