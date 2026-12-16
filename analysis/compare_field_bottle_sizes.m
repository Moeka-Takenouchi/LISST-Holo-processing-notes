% One row per sample: depth (m), field first/last, bottle first/last.
% Row 1 is the first image after the three size-bin definition rows.
folder = 'run';
fieldFile = fullfile(folder,'field.csv');
bottleFile = fullfile(folder,'bottle.csv');
ranges = [10  1 20  1 30
          20 21 40 31 60];  % Replace with your own intervals.

[field, bins] = readHolo(fieldFile);
[bottle, other] = readHolo(bottleFile);
assert(~strcmp(fieldFile,bottleFile),'Select different field and bottle files.')
assert(isequal(size(bins),size(other)) && all(abs(bins(:)-other(:)) < 0.002), ...
    'Field and bottle size bins differ.')
assert(~isempty(ranges) && size(ranges,2)==5 && all(isfinite(ranges(:))) && all(ranges(:,1)>=0), ...
    'Use one depth and four row numbers per sample.')
n = size(ranges,1);
checkRanges(ranges(:,2:3),size(field,1))
checkRanges(ranges(:,4:5),size(bottle,1))
diameter = bins(2,:)';
sizes = cell(n,1);
images = cell(n,2);
fig = figure('Color','w','Position',[100 100 950 340*ceil(n/2)]);
layout = tiledlayout(ceil(n/2),min(2,n),'TileSpacing','compact');
ax = gobjects(n,1);
for k = 1:n
    r = ranges(k,:);
    a = field(r(2):r(3),:);
    b = bottle(r(4):r(5),:);
    assert(all(all(isfinite([a(:,17:18); b(:,17:18)]))), 'Check IDs in interval %d.',k)
    depth = median(a(:,8),'omitnan');
    assert(isfinite(depth),'Missing field depth in interval %d.',k)
    [pa,na] = distribution(a);
    [pb,nb] = distribution(b);
    sizes{k} = table(repmat(k,size(diameter)),repmat(r(1),size(diameter)), ...
        repmat(depth,size(diameter)),diameter,pa,pb,'VariableNames', ...
        {'Sample','Depth_m','FieldDepth_m','Diameter_um','Field_pct','Bottle_pct'});
    images{k,1} = records(a,k,r(1),"Field",r(2));
    images{k,2} = records(b,k,r(1),"Bottle",r(4));

    ax(k) = nexttile(layout);
    semilogx(diameter,pa,'-',diameter,pb,'--','LineWidth',1.5)
    title(sprintf('(%c) Bottle %g m | field %.1f m',96+k,r(1),depth))
    legend(sprintf('In situ (n = %d)',na),sprintf('Ex situ (n = %d)',nb), ...
        'Location','northeast')
    grid on
end
if n > 1
    linkaxes(ax,'xy')
end
xlabel(layout,'Particle diameter (µm)')
ylabel(layout,'Particle volume per size class (%)')
writetable(vertcat(sizes{:}),fullfile(folder,'size_distribution.csv'))
writetable(vertcat(images{:}),fullfile(folder,'selected_images.csv'))
exportgraphics(fig,fullfile(folder,'size_distribution.png'),'Resolution',300)
exportgraphics(fig,fullfile(folder,'size_distribution.pdf'),'ContentType','vector')

function [A,bins] = readHolo(file)
    raw = readmatrix(file,'Delimiter',',','NumHeaderLines',0);
    assert(size(raw,2)>=26,'Expected HoloBatch volume classes from column 26.')
    for i = 1:min(12,size(raw,1)-3)
        bins = raw(i:i+2,26:end);
        if all(isfinite(bins(:))) && all(bins(1,:)>0) && ...
                all(diff(bins(2,:))>0) && all(all(diff(bins,1,1)>0))
            A = raw(i+3:end,:);
            return
        end
    end
    error('Cannot find size-bin definitions in %s.',file)
end

function checkRanges(rows,n)
    rows = sortrows(rows);
    assert(all(rows(:)==fix(rows(:))) && all(rows(:)>=1 & rows(:)<=n) && ...
        all(rows(:,1)<=rows(:,2)) && all(rows(2:end,1)>rows(1:end-1,2)), ...
        'Use non-overlapping inclusive image intervals within 1 to %d.',n)
end

function [pct,n] = distribution(A)
    ok = all(isfinite(A(:,[19 25:end])) & A(:,[19 25:end])>=0,2);
    n = sum(ok);
    total = sum(A(ok,25));
    assert(total>0,'No usable particle volume in a selected interval.')
    pct = 100*sum(A(ok,26:end),1)'/total;
end

function T = records(A,k,d,mode,first)
    n = size(A,1);
    T = table(repmat(k,n,1),repmat(d,n,1),repmat(mode,n,1), ...
        first+(0:n-1)',A(:,17),A(:,18),A(:,19),'VariableNames', ...
        {'Sample','Depth_m','Mode','Row','Deployment','Image','Count'});
end
