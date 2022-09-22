<template>
    <div class="sx-container q-pa-lg">
        <div class="sx-top">
            <div class="sx-title">
                {{object._label}}
            </div>
            <div>
                <slot name="action"></slot>
            </div>
        </div>
        
        <!-- <div class="flex grid-gap-025">
        </div> -->
        
        <div class="sx-table">
            <template v-for="(field, index) in cfg.fields" :key="index">
                <div class="sx-label">
                    {{ field.label }}
                </div>
                <div class="sx-value">
                    <div class="ellipsis" style="text-overflow: ellipsis">
                        {{object[index]}}
                    </div>
                </div>
            </template>
            <template v-if="object.attachments && object.attachments.length">
                <div class="sx-label">Attachments</div>
                <div class="sx-value">
                    <attachment-list :attachments="object.attachments"></attachment-list>
                </div>
            </template>
        </div>
    </div>
</template>


<style scoped type="text/css">
	
</style>

<script type="text/javascript">
import { ref, reactive } from 'vue';
import AttachmentList from "@screenx/core/components/AttachmentList";

export default {

    props: ["object", "cfg"],
    //emits: ["update:initialObject", "attached"],
    components: {
        AttachmentList,
    },

    // setup(props) {
    //     const object = reactive(props.initialObject);

    //     return {
    //         object,
    //     }
    // },
}
</script>
