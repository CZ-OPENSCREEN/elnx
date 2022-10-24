<template>
    <span class="sx-inline-list">
        <i v-if="separatorBefore" class="fas fa-circle q-mr-sm text-sx-dark-green"></i>
        <template v-if="!links">
            <template v-for="(l, i) in list" :key="l">
                <span class="q-mr-sm">{{ l }}</span>
                <i v-if="i < list.length-1" class="fas fa-circle q-mr-sm text-sx-dark-green"></i>
            </template>
        </template>
        <template v-else>
            <template v-for="(l, i) in list" :key="l[0]">
                <a :href="l[1]" :target="externalLinks ? '_blank' : ''" class="q-mr-sm">{{ l[0] }}
                    <i class="fas fa-external-link"></i>
                </a>
                <i v-if="i < list.length-1" class="fas fa-circle q-mr-sm text-sx-dark-green"></i>
            </template>
        </template>
    </span>
</template>

<script>
    export default {
        props: ["list", "links", "externalLinks", "separatorBefore"],
        methods: {}
    }
</script>