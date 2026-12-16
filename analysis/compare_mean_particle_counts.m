% Use the image selection saved by compare_field_bottle_sizes.m.
folder = 'run';
T = readtable(fullfile(folder,'selected_images.csv'),'TextType','string');
samples = unique(T.Sample);
modes = ["Field","Bottle"];
n = numel(samples);
means = nan(n,2);
used = zeros(n,2);
depth = zeros(n,1);
for i = 1:n
    rows = T.Sample==samples(i);
    depth(i) = T.Depth_m(find(rows,1));
    for j = 1:2
        counts = T.Count(rows & T.Mode==modes(j));
        counts = counts(isfinite(counts) & counts>=0 & counts==fix(counts));
        assert(~isempty(counts),'No valid counts in sample %d, mode %d.',i,j)
        used(i,j) = numel(counts);
        means(i,j) = mean(counts);  % Include images with zero detections.
    end
end
summary = table(samples,depth,used(:,1),used(:,2),means(:,1),means(:,2), ...
    'VariableNames',{'Sample','Depth_m','FieldN','BottleN','FieldMean','BottleMean'});
disp(summary)
writetable(summary,fullfile(folder,'mean_counts.csv'))

fig = figure('Color','w');
bar((1:n)-0.19,means(:,1),0.36)
hold on
bar((1:n)+0.19,means(:,2),0.36)
xticks(1:n)
xticklabels(string(depth))
xlabel('Depth (m)')
ylabel('Mean detections per image')
legend('In situ','Ex situ','Location','best')
grid on
exportgraphics(fig,fullfile(folder,'mean_counts.png'),'Resolution',300)
exportgraphics(fig,fullfile(folder,'mean_counts.pdf'),'ContentType','vector')
