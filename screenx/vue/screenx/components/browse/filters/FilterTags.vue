<template>
    <tag-widget v-model="tags" :model="filter.model" @blur="blurFn" :new-value="false"></tag-widget>
</template>

<script>
import TagWidget from "@screenx/core/components/forms/TagWidget.vue";

export default {
    components: {
        TagWidget
    },
    props: ["filter"],
    emits: ["eval"],
    data(){
        const tags = [];
        if(this.filter.value && this.filter.value.value){
            tags.push(...this.filter.value.value);
        }
        return {
            tags,
        }
    },
    methods: {
        blurFn(){
            // const value = this.tags.map(t=>t.name);
            this.$emit("eval", this.tags.length ? {
                value: this.tags.map(t=>t.name),
            } : null)
        }
    }
}
</script>