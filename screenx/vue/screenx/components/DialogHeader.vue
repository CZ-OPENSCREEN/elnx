<template>
    <q-toolbar :style="style" :class="{'bg-grey-3': !noBgClass}">
        <q-toolbar-title><slot></slot></q-toolbar-title>
        <div class="flex">
            <slot name="right"></slot>
            <q-btn v-if="closeButton" v-close-popup icon="fa fa-times" flat round>
                <q-tooltip>Close</q-tooltip>
            </q-btn>
        </div>
    </q-toolbar>
</template>

<script>
    export default {
        props: {
            closeButton: {
                type: Boolean,
                default: true,
            },
            fixed: {
                type: Boolean,
                default: false,
            },
            sticky: {
                type: Boolean,
                default: true,
            },
            noBgClass: {
                type: Boolean,
                default: false,
            }
        },
        computed: {
            style(){
                if(this.sticky){
                    return {
                        position: "sticky",
                        top: 0,
                        left: 0,
                        "z-index": 101,
                    };
                }
                else{
                    return null;
                }
            }
        }
    }
</script>