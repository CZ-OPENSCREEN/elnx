<template>
    <span v-if="inline" class="sx-list sx-inline-list">
        <i v-if="separatorBefore" class="fas fa-circle q-mr-sm text-sx-gray"></i>
        
        <template v-if="!links">
            <template v-for="(l, i) in list" :key="l">
                <span class="q-mr-sm">{{ l }}</span>
                <i v-if="i < list.length-1" class="fas fa-circle q-mr-sm text-sx-light-black"></i>
            </template>
        </template>
        
        <template v-else>
            <template v-for="(l, i) in list" :key="l[0]">
                <a :href="l[1]" :target="externalLinks ? '_blank' : ''" class="q-mr-sm">{{ l[0] }}
                    <i class="fas fa-external-link"></i>
                </a>
                <i v-if="i < list.length-1" class="fas fa-circle q-mr-sm text-sx-light-black"></i>
            </template>
        </template>

    </span>

    <div v-else class="sx-list">
        
        <template v-if="!links">
            <div class="flex items-baseline no-wrap" v-for="l in list" :key="l">
                <i v-if="list.length > 1" class="fas fa-circle q-mr-sm text-sx-dark-green"></i>
                <text-ellipsis :value="l" :maxLength="30"></text-ellipsis>
            </div>
        </template>
        
        <template v-else>
            <div class="flex items-baseline no-wrap" v-for="l in list" :key="l[0]">
                <i class="fas fa-circle q-mr-sm text-sx-light-black"></i>
                <a :href="l[1]" :target="externalLinks ? '_blank' : ''" class="q-mr-sm">{{ l[0] }}
                    <i class="fas fa-external-link"></i>
                </a>
            </div>
        </template>
        
    </div>
</template>

<script>
    import TextEllipsis from "@screenx/core/components/TextEllipsis.vue";
    export default {
        components: {TextEllipsis},
        props: ["list", "inline", "links", "externalLinks", "separatorBefore"],
        methods: {}
    }
</script>

<style>
    .sx-list i{
        font-size: 0.5rem;
    }

    .sx-list{
        text-align: left;
    }
</style>